"""API dependencies."""
from __future__ import annotations

from typing import AsyncIterator

from fastapi import Depends

from app.db.session import get_async_session


async def get_db() -> AsyncIterator:
    async with get_async_session() as session:
        yield session


__all__ = ['get_db']
