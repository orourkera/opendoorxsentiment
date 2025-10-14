"""CLI commands for database management."""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import click
from sqlalchemy import func, select

from app.db.session import get_async_session, init_db, sync_engine
from app.models.db import Base, Author, Cluster, Tweet

logger = logging.getLogger(__name__)


@click.group()
def db() -> None:
    """Database utility commands."""


@db.command('init')
@click.option('--drop', is_flag=True, help='Drop existing tables before init (dangerous).')
def db_init(drop: bool = False) -> None:
    """Initialize database schema."""

    if drop:
        logger.warning('Dropping existing tables...')
        Base.metadata.drop_all(bind=sync_engine)
    init_db()
    click.echo('Database initialized at %s' % Path(sync_engine.url.database))


@db.command('vacuum')
def db_vacuum() -> None:
    """Vacuum the SQLite database."""

    with sync_engine.begin() as conn:
        conn.exec_driver_sql('VACUUM;')
    click.echo('Database vacuum completed.')


@db.command('stats')
def db_stats() -> None:
    """Print basic table counts."""

    async def _stats() -> None:
        async with get_async_session() as session:
            tweet_count = await session.scalar(select(func.count()).select_from(Tweet)) or 0
            author_count = await session.scalar(select(func.count()).select_from(Author)) or 0
            cluster_count = await session.scalar(select(func.count()).select_from(Cluster)) or 0
            click.echo(f'Tweets: {tweet_count}\nAuthors: {author_count}\nClusters: {cluster_count}')

    asyncio.run(_stats())


__all__ = ['db']
