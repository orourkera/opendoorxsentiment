"""CLI commands for ingestion jobs."""
from __future__ import annotations

import asyncio
import logging
from typing import Optional

import click

from app.db.session import get_async_session
from app.ingest.queries import BucketQuery, load_bucket_queries
from app.ingest.service import IngestionService
from app.ingest.x_client import XApiClient
from app.utils.logging import setup_logging

logger = logging.getLogger(__name__)


@click.group()
def ingest() -> None:
    """Ingestion command group."""


@ingest.command('run')
@click.option('--bucket', multiple=True, help='Specific bucket(s) to ingest. Defaults to all.')
def ingest_run(bucket: tuple[str, ...]) -> None:
    """Run ingestion once for the configured buckets."""

    setup_logging()

    async def _run(selected_buckets: Optional[tuple[str, ...]]) -> None:
        async with get_async_session() as session:
            async with XApiClient() as client:
                service = IngestionService(client, session)
                if selected_buckets:
                    available = {b.name: b for b in load_bucket_queries()}
                    queries = [available[name] for name in selected_buckets if name in available]
                else:
                    queries = load_bucket_queries()
                result = await service.run_once(queries)
                for bucket_name, count in result.tweets_ingested.items():
                    logger.info('Bucket %s: %s tweets, %s authors',
                                bucket_name,
                                count,
                                result.authors_ingested.get(bucket_name, 0))

    asyncio.run(_run(bucket or None))


@ingest.command('backfill')
@click.option('--bucket', required=True, help='Bucket to backfill.')
@click.option('--pages', default=5, show_default=True, help='Number of pages to fetch.')
def ingest_backfill(bucket: str, pages: int) -> None:
    """Backfill historical data for a bucket."""

    setup_logging()

    async def _run() -> None:
        queries = {b.name: b for b in load_bucket_queries()}
        if bucket not in queries:
            raise click.ClickException(f'Unknown bucket: {bucket}')
        target: BucketQuery = queries[bucket]
        async with get_async_session() as session:
            async with XApiClient() as client:
                service = IngestionService(client, session)
                next_token: Optional[str] = None
                for _ in range(pages):
                    payload = await client.search_recent(target.query, next_token=next_token)
                    tweets, authors = service._parse_response(payload, target.name)  # type: ignore[attr-defined]
                    await repository.upsert_authors(session, list(authors.values()))
                    await repository.upsert_tweets(session, tweets)
                    next_token = payload.get('meta', {}).get('next_token')
                    if not next_token:
                        break
                    await asyncio.sleep(1)

    from app.db import repository  # local import to avoid circular

    asyncio.run(_run())


__all__ = ['ingest']
