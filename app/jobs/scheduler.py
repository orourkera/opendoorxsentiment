"""Apscheduler-based job runner."""
from __future__ import annotations

import asyncio
import logging
from datetime import timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.db.session import get_async_session
from app.clustering.service import ClusteringService
from app.clustering.influence import InfluenceScorer
from app.enrich.service import EnrichmentService
from app.ingest.service import IngestionService
from app.ingest.x_client import XApiClient
from app.utils.logging import setup_logging

logger = logging.getLogger(__name__)


async def run_ingestion_job() -> None:
    async with get_async_session() as session:
        async with XApiClient() as client:
            service = IngestionService(client, session)
            await service.run_once()


def build_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=timezone.utc)
    scheduler.add_job(run_ingestion_job, 'interval', minutes=30, id='ingestion')

    async def enrichment_wrapper() -> None:
        async with get_async_session() as session:
            service = EnrichmentService(session)
            await service.run()

    scheduler.add_job(enrichment_wrapper, 'interval', minutes=30, id='enrichment')

    async def clustering_wrapper() -> None:
        async with get_async_session() as session:
            service = ClusteringService(session)
            await service.run(since=None)

    scheduler.add_job(clustering_wrapper, 'cron', hour='*', minute=5, id='clustering')

    async def influence_wrapper() -> None:
        async with get_async_session() as session:
            scorer = InfluenceScorer(session)
            await scorer.run(days=7)

    scheduler.add_job(influence_wrapper, 'cron', hour=6, id='influence')

    return scheduler


def start_scheduler() -> None:
    setup_logging()
    scheduler = build_scheduler()
    scheduler.start()
    logger.info('Scheduler started with jobs: %s', scheduler.get_jobs())
    try:
        asyncio.get_event_loop().run_forever()
    except KeyboardInterrupt:  # pragma: no cover - manual stop
        scheduler.shutdown()


__all__ = ['start_scheduler', 'build_scheduler']
