"""Reporting CLI commands."""
from __future__ import annotations

import asyncio
import logging

import click

from app.db.session import get_async_session
from app.reporting.digest import build_digest, send_slack_digest
from app.utils.logging import setup_logging

logger = logging.getLogger(__name__)


@click.group()
def reporting() -> None:
    """Reporting helpers."""


@reporting.command('daily-digest')
@click.option('--hours', default=24, show_default=True)
@click.option('--send', is_flag=True, help='Send to configured Slack webhook.')
def reporting_daily_digest(hours: int, send: bool) -> None:
    """Generate daily digest markdown and optionally send to Slack."""

    setup_logging()

    async def _run() -> None:
        async with get_async_session() as session:
            markdown = await build_digest(session, hours=hours)
            click.echo(markdown)
            if send:
                await send_slack_digest(markdown)

    asyncio.run(_run())


__all__ = ['reporting']
