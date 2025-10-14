"""Daily digest generator."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from textwrap import dedent
from typing import Optional

import httpx
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import get_settings
from app.models.db import Author, Cluster, InfluenceScore, Tweet

logger = logging.getLogger(__name__)
_SETTINGS = get_settings()


async def build_digest(session: AsyncSession, *, hours: int = 24) -> str:
    window_start = datetime.now(timezone.utc) - timedelta(hours=hours)
    top_clusters_stmt = (
        select(Cluster)
        .where(Cluster.created_at >= window_start)
        .order_by(desc(Cluster.size))
        .limit(5)
    )
    clusters = (await session.execute(top_clusters_stmt)).scalars().all()

    top_tweets_stmt = (
        select(Tweet, Author)
        .join(Author, Author.id == Tweet.author_id)
        .where(Tweet.created_at >= window_start)
        .order_by(desc(Tweet.sentiment_score))
        .limit(5)
    )
    positive_tweets = await session.execute(top_tweets_stmt)

    negative_tweets_stmt = (
        select(Tweet, Author)
        .join(Author, Author.id == Tweet.author_id)
        .where(Tweet.created_at >= window_start)
        .order_by(Tweet.sentiment_score.asc())
        .limit(5)
    )
    negative_tweets = await session.execute(negative_tweets_stmt)

    influence_stmt = (
        select(InfluenceScore, Author)
        .join(Author, Author.id == InfluenceScore.author_id)
        .order_by(desc(InfluenceScore.composite_score))
        .limit(5)
    )
    influence_entries = await session.execute(influence_stmt)

    lines = [f"# Opendoor Sentiment Digest ({datetime.now(timezone.utc).date()})\n"]
    lines.append('## Top Clusters\n')
    if clusters:
        for cluster in clusters:
            keywords = ', '.join(cluster.keywords[:5])
            sentiment_display = f"{cluster.avg_sentiment:.2f}" if cluster.avg_sentiment is not None else 'n/a'
            lines.append(
                f"- **{cluster.label or 'Unnamed'}** (size {cluster.size}, sentiment {sentiment_display}) — {keywords}"
            )
    else:
        lines.append('No clusters found in window.')

    lines.append('\n## Positive Highlights\n')
    for tweet, author in positive_tweets:
        lines.append(f"- @{author.username} ({tweet.sentiment_score:+.2f}): {tweet.text[:200]}")

    lines.append('\n## Watchlist (Negative)\n')
    for tweet, author in negative_tweets:
        lines.append(f"- @{author.username} ({tweet.sentiment_score:+.2f}): {tweet.text[:200]}")

    lines.append('\n## Influence Movers\n')
    for score, author in influence_entries:
        lines.append(
            f"- @{author.username} — score {score.composite_score:.1f}, followers {author.followers_count}, engagement {score.engagement_rate}\n"
        )

    return '\n'.join(lines)


async def send_slack_digest(markdown: str) -> None:
    if not _SETTINGS.slack_webhook_url:
        logger.warning('Slack webhook not configured; skipping digest delivery')
        return
    payload = {'text': markdown}
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(_SETTINGS.slack_webhook_url, json=payload)
        response.raise_for_status()
        logger.info('Digest delivered to Slack')


__all__ = ['build_digest', 'send_slack_digest']
