"""Data access helper functions."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Iterable, Sequence, Tuple

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db import Author, IngestionState, Tweet, TweetEmbedding
from app.models.schemas import AuthorSchema, IngestionStateSchema, TweetEmbeddingSchema, TweetSchema

logger = logging.getLogger(__name__)


async def upsert_authors(session: AsyncSession, authors: Sequence[AuthorSchema]) -> None:
    """Upsert a batch of authors."""

    for payload in authors:
        existing = await session.get(Author, payload.id)
        if existing:
            for field, value in payload.model_dump(exclude={'raw_payload'}).items():
                setattr(existing, field, value)
            existing.raw_payload = payload.raw_payload
            existing.last_seen_at = datetime.utcnow()
        else:
            author = Author(**payload.model_dump())
            session.add(author)
    try:
        await session.commit()
    except IntegrityError:
        logger.exception('Failed to upsert authors; rolling back')
        await session.rollback()
        raise


async def upsert_tweets(session: AsyncSession, tweets: Sequence[TweetSchema]) -> None:
    """Upsert tweets and maintain updated timestamp."""

    for payload in tweets:
        existing = await session.get(Tweet, payload.id)
        if existing:
            for field, value in payload.model_dump(exclude={'raw_payload'}).items():
                setattr(existing, field, value)
            existing.raw_payload = payload.raw_payload
        else:
            tweet = Tweet(**payload.model_dump())
            session.add(tweet)
    try:
        await session.commit()
    except IntegrityError:
        logger.exception('Failed to upsert tweets; rolling back')
        await session.rollback()
        raise


async def save_embeddings(session: AsyncSession, embeddings: Iterable[TweetEmbeddingSchema]) -> None:
    """Persist tweet embeddings."""

    for embedding in embeddings:
        existing = await session.scalar(
            select(TweetEmbedding).where(TweetEmbedding.tweet_id == embedding.tweet_id)
        )
        if existing:
            existing.vector = embedding.vector
            existing.model_name = embedding.model_name
        else:
            session.add(TweetEmbedding(**embedding.model_dump()))
    await session.commit()


async def update_ingestion_state(session: AsyncSession, state: IngestionStateSchema) -> None:
    """Persist ingestion cursor state."""

    existing = await session.get(IngestionState, state.endpoint)
    payload = state.model_dump()
    if existing:
        for field, value in payload.items():
            setattr(existing, field, value)
    else:
        session.add(IngestionState(**payload))
    await session.commit()


async def get_ingestion_state(session: AsyncSession, endpoint: str) -> IngestionState | None:
    """Fetch ingestion state for an endpoint."""

    return await session.get(IngestionState, endpoint)


async def get_tweets_missing_sentiment(session: AsyncSession, limit: int = 100) -> list[Tweet]:
    """Fetch tweets without sentiment annotations."""

    stmt = (
        select(Tweet)
        .where(Tweet.sentiment_label.is_(None))
        .order_by(Tweet.created_at.desc())
        .limit(limit)
        .options(selectinload(Tweet.author))
    )
    results = await session.execute(stmt)
    return list(results.scalars().all())


async def get_tweets_missing_embeddings(session: AsyncSession, limit: int = 100) -> list[Tweet]:
    """Fetch tweets without embeddings."""

    stmt = (
        select(Tweet)
        .outerjoin(TweetEmbedding, Tweet.id == TweetEmbedding.tweet_id)
        .where(TweetEmbedding.id.is_(None))
        .order_by(Tweet.created_at.desc())
        .limit(limit)
        .options(selectinload(Tweet.author))
    )
    results = await session.execute(stmt)
    return list(results.scalars().all())


async def get_embeddings_for_clustering(
    session: AsyncSession,
    *,
    since: datetime | None = None,
    limit: int = 2000,
) -> list[Tuple[Tweet, TweetEmbedding]]:
    """Fetch tweets with embeddings for clustering runs."""

    stmt = (
        select(Tweet, TweetEmbedding)
        .join(TweetEmbedding, Tweet.id == TweetEmbedding.tweet_id)
        .order_by(Tweet.created_at.desc())
        .limit(limit)
    )
    if since:
        stmt = stmt.where(Tweet.created_at >= since)
    results = await session.execute(stmt)
    records = results.all()
    return [(row[0], row[1]) for row in records]


__all__ = [
    'upsert_authors',
    'upsert_tweets',
    'save_embeddings',
    'update_ingestion_state',
    'get_ingestion_state',
    'get_tweets_missing_sentiment',
    'get_tweets_missing_embeddings',
    'get_embeddings_for_clustering',
]
