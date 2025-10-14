"""HTTP client for interacting with the X API."""
from __future__ import annotations

import asyncio
import base64
import logging
from typing import Any, Dict, Optional

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config.settings import get_settings
from app.ingest.rate_limit import RateLimitState, RateLimitExceeded

logger = logging.getLogger(__name__)
_SETTINGS = get_settings()


class XApiError(Exception):
    """Raised when the X API returns an error response."""


class XApiClient:
    base_url = 'https://api.twitter.com/2'
    oauth_url = 'https://api.twitter.com/oauth2/token'

    def __init__(self, *, rate_limit_state: Optional[RateLimitState] = None) -> None:
        self.rate_limits = rate_limit_state or RateLimitState(safety_buffer_pct=_SETTINGS.rate_limit_buffer_pct)
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(10.0, read=30.0))
        self._bearer_token: Optional[str] = _SETTINGS.x_bearer_token
        self._token_lock = asyncio.Lock()

    async def __aenter__(self) -> 'XApiClient':
        await self.ensure_token()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:  # type: ignore[override]
        await self._client.aclose()

    async def ensure_token(self) -> None:
        if self._bearer_token:
            return
        async with self._token_lock:
            if self._bearer_token:
                return
            await self._fetch_bearer_token()

    async def _fetch_bearer_token(self) -> None:
        logger.info('Requesting bearer token from X API at %s', self.oauth_url)
        auth_token = base64.b64encode(f"{_SETTINGS.x_api_key}:{_SETTINGS.x_api_secret}".encode()).decode()
        headers = {
            'Authorization': f'Basic {auth_token}',
            'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
        }
        data = {'grant_type': 'client_credentials'}
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(self.oauth_url, headers=headers, data=data)
        if response.status_code != 200:
            logger.error('Failed to retrieve bearer token: %s %s', response.status_code, response.text)
            raise XApiError(f'Failed to retrieve bearer token: {response.status_code}')
        payload = response.json()
        self._bearer_token = payload.get('access_token')
        if not self._bearer_token:
            raise XApiError('Bearer token missing in response')
        logger.info('Bearer token acquired')

    @retry(
        reraise=True,
        retry=retry_if_exception_type((httpx.HTTPError, XApiError)),
        wait=wait_exponential(multiplier=1, min=1, max=30),
        stop=stop_after_attempt(5),
    )
    async def _request(self, method: str, endpoint: str, *, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        await self.ensure_token()
        url = f'{self.base_url}{endpoint}'
        headers = {'Authorization': f'Bearer {self._bearer_token}'}
        await self.rate_limits.wait_for_slot(endpoint)
        response = await self._client.request(method, url, headers=headers, params=params)
        self.rate_limits.decrement(endpoint)
        self.rate_limits.update_from_headers(endpoint, response.headers)  # type: ignore[arg-type]
        if response.status_code >= 400:
            logger.error('X API error (%s): %s', response.status_code, response.text)
            raise XApiError(f'{response.status_code}: {response.text}')
        return response.json()

    async def search_recent(
        self,
        query: str,
        *,
        since_id: Optional[str] = None,
        next_token: Optional[str] = None,
        max_results: int = 100,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            'query': query,
            'max_results': max(10, min(max_results, 100)),
            'tweet.fields': 'author_id,created_at,lang,public_metrics,referenced_tweets',
            'expansions': 'author_id',
            'user.fields': 'created_at,description,location,public_metrics,verified',
        }
        if since_id:
            params['since_id'] = since_id
        if next_token:
            params['next_token'] = next_token
        return await self._request('GET', '/tweets/search/recent', params=params)

    async def lookup_users(self, user_ids: list[str]) -> Dict[str, Any]:
        if not user_ids:
            return {}
        params = {
            'ids': ','.join(user_ids),
            'user.fields': 'created_at,description,location,public_metrics,verified',
        }
        return await self._request('GET', '/users', params=params)


__all__ = ['XApiClient', 'XApiError']
