"""CLI for running enrichment pipeline."""
from __future__ import annotations

import asyncio
import logging

import click

from app.db.session import get_async_session
from app.enrich.service import EnrichmentService
from app.utils.logging import setup_logging

logger = logging.getLogger(__name__)


@click.group()
def enrich() -> None:
    """Enrichment workflow commands."""


@enrich.command('run')
@click.option('--batch-size', default=64, show_default=True)
def enrich_run(batch_size: int) -> None:
    """Run enrichment pipeline once."""

    setup_logging()

    async def _run() -> None:
        async with get_async_session() as session:
            service = EnrichmentService(session)
            await service.run(batch_size=batch_size)

    asyncio.run(_run())


__all__ = ['enrich']
