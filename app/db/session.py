"""Database engine and session helpers."""
from __future__ import annotations

from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import AsyncIterator, Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config.settings import get_settings
from app.models.db import Base

_SETTINGS = get_settings()
_DB_PATH: Path = _SETTINGS.data_dir / 'opendoor.db'
_ASYNC_DATABASE_URL = f'sqlite+aiosqlite:///{_DB_PATH}'
_SYNC_DATABASE_URL = f'sqlite:///{_DB_PATH}'

async_engine: AsyncEngine = create_async_engine(
    _ASYNC_DATABASE_URL,
    echo=False,
    future=True,
)
async_session_factory = async_sessionmaker(async_engine, expire_on_commit=False)

sync_engine: Engine = create_engine(_SYNC_DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=sync_engine, expire_on_commit=False)


def init_db() -> None:
    """Create database tables if they do not exist."""

    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=sync_engine)


@asynccontextmanager
async def get_async_session() -> AsyncIterator[AsyncSession]:
    """Provide an async session context manager."""

    async with async_session_factory() as session:
        yield session


@contextmanager
def get_session() -> Iterator[Session]:
    """Provide a sync session context manager."""

    with SessionLocal() as session:
        yield session


__all__ = ['async_engine', 'sync_engine', 'get_async_session', 'get_session', 'init_db']
