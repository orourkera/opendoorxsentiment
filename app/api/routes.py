"""FastAPI route definitions."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.schemas import ClusterDetailOut, ClusterOut, InfluenceOut, TweetOut, AuthorOut
from app.api.dependencies import get_db
from app.models.db import Author, Cluster, ClusterMember, InfluenceScore, Tweet

router = APIRouter()


@router.get('/health')
async def healthcheck() -> dict[str, str]:
    return {'status': 'ok'}


@router.get('/tweets', response_model=List[TweetOut])
async def list_tweets(
    bucket: Optional[str] = None,
    sentiment: Optional[str] = Query(None, pattern='^(positive|negative|neutral)$'),
    hours: int = Query(72, ge=1, le=720),
    limit: int = Query(100, ge=1, le=500),
    session: AsyncSession = Depends(get_db),
) -> List[TweetOut]:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    stmt = (
        select(Tweet)
        .options(selectinload(Tweet.author))
        .where(Tweet.created_at >= since)
        .order_by(desc(Tweet.created_at))
        .limit(limit)
    )
    if bucket:
        stmt = stmt.where(Tweet.bucket_primary == bucket)
    if sentiment:
        stmt = stmt.where(Tweet.sentiment_label == sentiment.title())
    results = await session.execute(stmt)
    tweets = results.scalars().all()
    return [
        TweetOut(
            id=tweet.id,
            text=tweet.text,
            created_at=tweet.created_at,
            sentiment_label=tweet.sentiment_label,
            sentiment_score=tweet.sentiment_score,
            bucket_primary=tweet.bucket_primary,
            bucket_confidence=tweet.bucket_confidence,
            is_complaint=tweet.is_complaint,
            is_suggestion=tweet.is_suggestion,
            insight_topics=tweet.insight_topics or [],
            cleaned_text=tweet.cleaned_text,
            author=AuthorOut(
                id=tweet.author.id,
                name=tweet.author.name,
                username=tweet.author.username,
                followers_count=tweet.author.followers_count,
                verified=tweet.author.verified,
            ),
        )
        for tweet in tweets if tweet.author
    ]


@router.get('/clusters', response_model=List[ClusterOut])
async def list_clusters(
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
) -> List[ClusterOut]:
    stmt = (
        select(Cluster)
        .order_by(desc(Cluster.created_at))
        .limit(limit)
    )
    results = await session.execute(stmt)
    clusters = results.scalars().all()
    return [
        ClusterOut(
            id=cluster.id,
            label=cluster.label,
            size=cluster.size,
            bucket_primary=cluster.bucket_primary,
            bucket_secondary=cluster.bucket_secondary,
            keywords=cluster.keywords,
            avg_sentiment=cluster.avg_sentiment,
            median_sentiment=cluster.median_sentiment,
            created_at=cluster.created_at,
        )
        for cluster in clusters
    ]


@router.get('/clusters/{cluster_id}', response_model=ClusterDetailOut)
async def cluster_detail(cluster_id: int, session: AsyncSession = Depends(get_db)) -> ClusterDetailOut:
    stmt = (
        select(Cluster)
        .options(selectinload(Cluster.members).selectinload(ClusterMember.tweet).selectinload(Tweet.author))
        .where(Cluster.id == cluster_id)
    )
    result = await session.execute(stmt)
    cluster = result.scalars().first()
    if not cluster:
        raise HTTPException(status_code=404, detail='Cluster not found')
    top_tweets = [
        TweetOut(
            id=member.tweet.id,
            text=member.tweet.text,
            created_at=member.tweet.created_at,
            sentiment_label=member.tweet.sentiment_label,
            sentiment_score=member.tweet.sentiment_score,
            bucket_primary=member.tweet.bucket_primary,
            bucket_confidence=member.tweet.bucket_confidence,
            is_complaint=member.tweet.is_complaint,
            is_suggestion=member.tweet.is_suggestion,
            insight_topics=member.tweet.insight_topics or [],
            cleaned_text=member.tweet.cleaned_text,
            author=AuthorOut(
                id=member.tweet.author.id,
                name=member.tweet.author.name,
                username=member.tweet.author.username,
                followers_count=member.tweet.author.followers_count,
                verified=member.tweet.author.verified,
            ),
        )
        for member in cluster.members[:20] if member.tweet and member.tweet.author
    ]
    return ClusterDetailOut(
        id=cluster.id,
        label=cluster.label,
        size=cluster.size,
        bucket_primary=cluster.bucket_primary,
        bucket_secondary=cluster.bucket_secondary,
        keywords=cluster.keywords,
        avg_sentiment=cluster.avg_sentiment,
        median_sentiment=cluster.median_sentiment,
        created_at=cluster.created_at,
        top_tweets=top_tweets,
    )


@router.get('/influence', response_model=List[InfluenceOut])
async def influence_leaderboard(
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
) -> List[InfluenceOut]:
    stmt = (
        select(InfluenceScore, Author)
        .join(Author, Author.id == InfluenceScore.author_id)
        .order_by(desc(InfluenceScore.composite_score))
        .limit(limit)
    )
    results = await session.execute(stmt)
    entries = results.all()
    return [
        InfluenceOut(
            author_id=author.id,
            followers_count=author.followers_count,
            composite_score=score.composite_score,
            engagement_rate=score.engagement_rate,
            posting_frequency=score.posting_frequency,
            sentiment_weight=score.sentiment_weight,
            window_start=score.window_start,
            window_end=score.window_end,
        )
        for score, author in entries
    ]


__all__ = ['router']
