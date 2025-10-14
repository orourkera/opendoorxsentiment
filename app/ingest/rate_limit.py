"""Simple client-side rate limit manager for X API."""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class RateLimitBucket:
    limit: int
    remaining: int
    reset_epoch: int

    @property
    def reset_time(self) -> datetime:
        return datetime.fromtimestamp(self.reset_epoch, tz=timezone.utc)


class RateLimitExceeded(Exception):
    """Raised when sleeping for rate limit would exceed allowed threshold."""


@dataclass
class RateLimitState:
    safety_buffer_pct: float = 0.1
    buckets: Dict[str, RateLimitBucket] = field(default_factory=dict)

    def update_from_headers(self, endpoint: str, headers: Dict[str, str]) -> None:
        try:
            limit = int(headers.get('x-rate-limit-limit', '0'))
            remaining = int(headers.get('x-rate-limit-remaining', '0'))
            reset = int(headers.get('x-rate-limit-reset', '0'))
        except ValueError:
            logger.debug('Missing rate limit headers for endpoint %s', endpoint)
            return
        self.buckets[endpoint] = RateLimitBucket(limit=limit, remaining=remaining, reset_epoch=reset)
        logger.debug('Rate limit updated for %s: %s remaining of %s, resets at %s',
                     endpoint,
                     remaining,
                     limit,
                     datetime.fromtimestamp(reset, tz=timezone.utc))

    async def wait_for_slot(self, endpoint: str) -> None:
        bucket = self.buckets.get(endpoint)
        if not bucket:
            return
        if bucket.limit <= 0:
            return
        buffer_threshold = int(bucket.limit * self.safety_buffer_pct)
        if bucket.remaining <= buffer_threshold:
            sleep_for = bucket.reset_epoch - int(time.time()) + 1
            if sleep_for > 0:
                if sleep_for > 60:
                    raise RateLimitExceeded(f'{endpoint} reset in {sleep_for}s')
                logger.warning('Rate limit near exhaustion for %s; sleeping %ss', endpoint, sleep_for)
                await asyncio.sleep(sleep_for)

    def decrement(self, endpoint: str) -> None:
        bucket = self.buckets.get(endpoint)
        if bucket and bucket.remaining > 0:
            bucket.remaining -= 1


__all__ = ['RateLimitState', 'RateLimitExceeded']
