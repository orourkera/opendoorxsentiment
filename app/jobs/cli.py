"""Job execution commands."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

import click

from app.db.session import get_async_session
from app.utils.logging import setup_logging

logger = logging.getLogger(__name__)


@click.group()
def jobs() -> None:
    """Scheduled job helpers."""


@jobs.command('clustering')
@click.option('--limit', default=2000, show_default=True, help='Max tweets to cluster per run.')
@click.option('--since-hours', default=72, show_default=True, help='Only include tweets newer than this many hours.')
def jobs_clustering(limit: int, since_hours: int) -> None:
    """Run clustering job once."""

    setup_logging()

    async def _run() -> None:
        since = datetime.now(timezone.utc) - timedelta(hours=since_hours)
        from app.clustering.service import ClusteringService

        async with get_async_session() as session:
            service = ClusteringService(session)
            clusters = await service.run(limit=limit, since=since)
            logger.info('Generated %s clusters', clusters)

    asyncio.run(_run())


@jobs.command('influence')
@click.option('--window-days', default=7, show_default=True)
def jobs_influence(window_days: int) -> None:
    """Compute influence scores."""

    setup_logging()

    async def _run() -> None:
        from app.clustering.influence import InfluenceScorer

        async with get_async_session() as session:
            scorer = InfluenceScorer(session)
            count = await scorer.run(days=window_days)
            logger.info('Computed influence scores for %s authors', count)

    asyncio.run(_run())


__all__ = ['jobs']
