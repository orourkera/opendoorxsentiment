"""Influence scoring helpers."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import Float, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db import Author, InfluenceScore, Tweet

logger = logging.getLogger(__name__)


class InfluenceScorer:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def run(self, *, days: int = 7) -> int:
        window_end = datetime.now(timezone.utc)
        window_start = window_end - timedelta(days=days)
        stmt = (
            select(
                Tweet.author_id,
                func.count(Tweet.id).label('tweet_count'),
                func.avg(Tweet.like_count + Tweet.retweet_count + Tweet.quote_count + Tweet.reply_count).label('engagement'),
                func.avg(Tweet.sentiment_score).label('sentiment_avg'),
                func.max(Author.followers_count).label('followers'),
            )
            .join(Author, Author.id == Tweet.author_id)
            .where(Tweet.created_at >= window_start, Tweet.created_at <= window_end)
            .group_by(Tweet.author_id)
        )
        results = await self.session.execute(stmt)
        inserted = 0
        for row in results:
            follower_count = row.followers or 0
            engagement = row.engagement or 0.0
            tweet_count = row.tweet_count or 0
            sentiment_avg = row.sentiment_avg or 0.0
            posting_frequency = tweet_count / days
            sentiment_weight = abs(sentiment_avg) if sentiment_avg is not None else 0.0
            composite = float(follower_count * 0.001 + engagement * 0.5 + posting_frequency * 5 + sentiment_weight * 10)
            self.session.add(
                InfluenceScore(
                    author_id=row.author_id,
                    window_start=window_start,
                    window_end=window_end,
                    follower_count=follower_count,
                    engagement_rate=engagement,
                    posting_frequency=posting_frequency,
                    sentiment_weight=sentiment_weight,
                    composite_score=composite,
                )
            )
            inserted += 1
        await self.session.commit()
        logger.info('Computed influence scores for %s authors', inserted)
        return inserted


__all__ = ['InfluenceScorer']
