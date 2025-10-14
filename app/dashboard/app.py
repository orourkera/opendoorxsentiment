"""Streamlit dashboard for sentiment monitoring."""
from __future__ import annotations

import datetime as dt
from collections import Counter

import pandas as pd
import plotly.express as px
import streamlit as st
import sys
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.db.session import SessionLocal
from app.models.db import Author, Tweet
from app.enrich.feedback import detect_feedback
from app.enrich.text import strip_handles


@st.cache_data(ttl=300)
def load_tweets(_session: Session, hours: int, bucket: str | None) -> pd.DataFrame:
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)
    stmt = select(Tweet, Author).join(Author).where(Tweet.created_at >= since)
    if bucket and bucket != 'all':
        stmt = stmt.where(Tweet.bucket_primary == bucket)
    results = _session.execute(stmt).all()
    data = []
    for tweet, author in results:
        data.append(
            {
                'tweet_id': tweet.id,
                'text': tweet.text,
                'cleaned_text': getattr(tweet, 'cleaned_text', None) or strip_handles(tweet.text),
                'created_at': tweet.created_at,
                'bucket_primary': tweet.bucket_primary,
                'sentiment_score': tweet.sentiment_score,
                'sentiment_label': tweet.sentiment_label,
                'author': author.username,
                'followers': author.followers_count,
                'is_complaint': bool(getattr(tweet, 'is_complaint', False)),
                'is_suggestion': bool(getattr(tweet, 'is_suggestion', False)),
                'insight_topics': getattr(tweet, 'insight_topics', []) or [],
            }
        )
    df = pd.DataFrame(data)
    if not df.empty:
        df['insight_topics'] = df['insight_topics'].apply(lambda v: v if isinstance(v, list) else [])
    return df


def sentiment_timeline(df: pd.DataFrame) -> None:
    if df.empty:
        st.info('No tweets available for selected filters.')
        return
    df = df.copy()
    df['created_at'] = pd.to_datetime(df['created_at'])
    df.set_index('created_at', inplace=True)
    def net_sentiment(group: pd.DataFrame) -> float:
        total = len(group)
        if total == 0:
            return 0.0
        positive = (group['sentiment_label'].str.lower() == 'positive').sum()
        negative = (group['sentiment_label'].str.lower() == 'negative').sum()
        return (positive - negative) / total

    grouped = df.resample('1H').apply(net_sentiment)
    grouped.name = 'net_sentiment'
    fig = px.line(
        grouped,
        labels={'value': 'Net sentiment (positive share minus negative share)', 'created_at': 'Time'},
    )
    st.plotly_chart(fig, use_container_width=True)

    overall = net_sentiment(df)
    sentiment_label = sentiment_bucket(overall)
    st.caption(f'Overall net sentiment for period: {sentiment_label} (score {overall:.2f})')

def feedback_overview(df: pd.DataFrame) -> None:
    st.subheader('Feedback Insights')
    if df.empty:
        st.info('No data available for feedback analysis.')
        return

    complaints = df[df['is_complaint']].copy()
    suggestions = df[df['is_suggestion']].copy()

    def sentiment_bucket(score: float | None) -> str:
        if score is None:
            return 'unknown'
        if score <= -0.6:
            return 'very negative'
        if score <= -0.2:
            return 'negative'
        if score >= 0.6:
            return 'very positive'
        if score >= 0.2:
            return 'positive'
        return 'neutral'

    if not complaints.empty:
        complaints['sentiment_scale'] = complaints['sentiment_score'].apply(sentiment_bucket)
        complaints['topics'] = complaints['insight_topics'].apply(lambda t: ', '.join(t) if t else 'general')
        complaints['text_wrapped'] = complaints['cleaned_text']
        order_map = {
            'very negative': 0,
            'negative': 1,
            'neutral': 2,
            'positive': 3,
            'very positive': 4,
        }
        complaints['sentiment_order'] = complaints['sentiment_scale'].map(order_map).fillna(2)
    if not suggestions.empty:
        suggestions['sentiment_scale'] = suggestions['sentiment_score'].apply(sentiment_bucket)
        suggestions['topics'] = suggestions['insight_topics'].apply(lambda t: ', '.join(t) if t else 'product_ideas')
        suggestions['text_wrapped'] = suggestions['cleaned_text']
        order_map = {
            'very negative': 0,
            'negative': 1,
            'neutral': 2,
            'positive': 3,
            'very positive': 4,
        }
        suggestions['sentiment_order'] = suggestions['sentiment_scale'].map(order_map).fillna(2)

    col1, col2, col3 = st.columns(3)
    col1.metric('Total Tweets', len(df))
    col2.metric('Complaints', len(complaints))
    col3.metric('Suggestions', len(suggestions))

    topic_series = df['insight_topics'].explode().dropna()
    if not topic_series.empty:
        topic_counts = topic_series.value_counts().reset_index()
        topic_counts.columns = ['topic', 'count']
        fig = px.bar(topic_counts, x='topic', y='count', title='Topics Mentioned')
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info('No topics detected yet.')

    with st.expander('Complaint Samples', expanded=False):
        if complaints.empty:
            st.write('No complaints detected.')
        else:
            st.dataframe(
                complaints[['created_at', 'author', 'sentiment_scale', 'topics', 'text_wrapped', 'sentiment_order']]
                .rename(columns={'sentiment_scale': 'sentiment', 'text_wrapped': 'text'})
                .sort_values(['sentiment_order', 'created_at'])
                .drop(columns=['sentiment_order'])
                .head(10)
            )
            st.caption('Sentiment buckets and topics derived heuristically; text is alias-free.')

    with st.expander('Suggestion Samples', expanded=False):
        if suggestions.empty:
            st.write('No suggestions detected.')
        else:
            st.dataframe(
                suggestions[['created_at', 'author', 'sentiment_scale', 'topics', 'text_wrapped', 'sentiment_order']]
                .rename(columns={'sentiment_scale': 'sentiment', 'text_wrapped': 'text'})
                .sort_values(['sentiment_order', 'created_at'])
                .drop(columns=['sentiment_order'])
                .head(10)
            )
            st.caption('Sentiment buckets and topics derived heuristically; text is alias-free.')


def main() -> None:
    st.set_page_config(page_title='Opendoor Sentiment Monitor', layout='wide')
    st.title('Opendoor X Sentiment Monitor')

    with SessionLocal() as session:
        buckets = ['all', 'buying', 'selling', 'competition', 'leadership', 'business_analysis', 'growth_levers', 'opportunities']
        bucket = st.sidebar.selectbox('Bucket', buckets)
        hours = st.sidebar.slider('Lookback (hours)', min_value=6, max_value=240, value=72)

        tweets_df = load_tweets(session, hours, bucket if bucket != 'all' else None)
        st.subheader('Sentiment Timeline')
        sentiment_timeline(tweets_df)

        feedback_overview(tweets_df)


if __name__ == '__main__':
    main()
