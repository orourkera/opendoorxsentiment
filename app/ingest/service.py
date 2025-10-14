"""Ingestion service orchestrating X API fetches and persistence."""
from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository
from app.ingest.queries import BucketQuery, load_bucket_queries
from app.ingest.rate_limit import RateLimitExceeded
from app.ingest.x_client import XApiClient, XApiError
from app.models.schemas import AuthorSchema, IngestionStateSchema, TweetSchema

logger = logging.getLogger(__name__)


class IngestionResult:
    """Summary of an ingestion pass."""

    def __init__(self) -> None:
        self.tweets_ingested: Dict[str, int] = defaultdict(int)
        self.authors_ingested: Dict[str, int] = defaultdict(int)

    def record(self, bucket: str, tweets: int, authors: int) -> None:
        self.tweets_ingested[bucket] += tweets
        self.authors_ingested[bucket] += authors


class IngestionService:
    """Coordinates pulling tweets for configured queries."""

    def __init__(self, client: XApiClient, session: AsyncSession) -> None:
        self.client = client
        self.session = session

    async def run_once(self, bucket_queries: Optional[List[BucketQuery]] = None) -> IngestionResult:
        queries = bucket_queries or load_bucket_queries()
        result = IngestionResult()
        for bucket_query in queries:
            try:
                tweets, authors = await self._ingest_bucket(bucket_query)
                result.record(bucket_query.name, len(tweets), len(authors))
            except Exception:  # pragma: no cover - pipeline errors logged and re-raised
                logger.exception('Failed ingest for bucket %s', bucket_query.name)
                raise
        return result

    async def _ingest_bucket(self, bucket_query: BucketQuery) -> tuple[List[TweetSchema], List[AuthorSchema]]:
        endpoint_state = await repository.get_ingestion_state(self.session, bucket_query.name)
        since_id = endpoint_state.last_tweet_id if endpoint_state else None
        next_token: Optional[str] = None
        collected_tweets: List[TweetSchema] = []
        collected_authors: Dict[str, AuthorSchema] = {}

        while True:
            try:
                payload = await self.client.search_recent(
                    bucket_query.query, since_id=since_id, next_token=next_token
                )
            except RateLimitExceeded as exc:
                logger.warning('Rate limit exceeded for %s: %s', bucket_query.name, exc)
                break
            except XApiError as exc:
                if '429' in str(exc):
                    logger.warning('Rate limited by API for %s; aborting ingest', bucket_query.name)
                    break
                raise
            tweets, authors = self._parse_response(payload, bucket_query.name)
            if not tweets:
                break
            await repository.upsert_authors(self.session, list(authors.values()))
            await repository.upsert_tweets(self.session, tweets)
            collected_tweets.extend(tweets)
            collected_authors.update(authors)

            meta = payload.get('meta', {})
            next_token = meta.get('next_token')
            newest_id = meta.get('newest_id')
            result_count = meta.get('result_count', 0)
            bucket_state = self.client.rate_limits.buckets.get('/tweets/search/recent')
            if newest_id:
                state = IngestionStateSchema(
                    endpoint=bucket_query.name,
                    last_tweet_id=newest_id,
                    last_run_at=datetime.now(timezone.utc),
                    remaining_quota=bucket_state.remaining if bucket_state else None,
                    reset_at=bucket_state.reset_time if bucket_state else None,
                )
                await repository.update_ingestion_state(self.session, state)
            if not next_token or result_count == 0:
                break
            await asyncio.sleep(1)  # polite pause between pages

        return collected_tweets, list(collected_authors.values())

    def _parse_response(
        self, payload: Dict[str, Any], bucket_name: str
    ) -> tuple[List[TweetSchema], Dict[str, AuthorSchema]]:
        data = payload.get('data', [])
        includes = payload.get('includes', {})
        users = {user['id']: user for user in includes.get('users', [])}
        tweets: List[TweetSchema] = []
        authors: Dict[str, AuthorSchema] = {}

        for item in data:
            author_id = item['author_id']
            public_metrics = item.get('public_metrics', {})
            tweet_schema = TweetSchema(
                id=item['id'],
                author_id=author_id,
                text=item.get('text', ''),
                created_at=datetime.fromisoformat(item['created_at'].replace('Z', '+00:00')),
                lang=item.get('lang'),
                like_count=public_metrics.get('like_count'),
                reply_count=public_metrics.get('reply_count'),
                retweet_count=public_metrics.get('retweet_count'),
                quote_count=public_metrics.get('quote_count'),
                raw_payload=item,
                bucket_primary=bucket_name,
            )
            tweets.append(tweet_schema)

            if author_id in users:
                user = users[author_id]
                user_metrics = user.get('public_metrics', {})
                authors[author_id] = AuthorSchema(
                    id=user['id'],
                    name=user.get('name', ''),
                    username=user.get('username', ''),
                    description=user.get('description'),
                    followers_count=user_metrics.get('followers_count'),
                    following_count=user_metrics.get('following_count'),
                    tweet_count=user_metrics.get('tweet_count'),
                    listed_count=user_metrics.get('listed_count'),
                    verified=user.get('verified', False),
                    created_at=datetime.fromisoformat(user['created_at'].replace('Z', '+00:00'))
                    if user.get('created_at')
                    else None,
                    raw_payload=user,
                )
        return tweets, authors


__all__ = ['IngestionService', 'IngestionResult']
