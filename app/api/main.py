"""FastAPI application factory."""
from __future__ import annotations

from fastapi import FastAPI, Request
from prometheus_client import Counter, CONTENT_TYPE_LATEST, generate_latest
from starlette.responses import PlainTextResponse

from app.api.routes import router as api_router
from app.utils.logging import setup_logging

request_counter = Counter('api_requests_total', 'Total API requests', ['path'])


def create_app() -> FastAPI:
    setup_logging()
    app = FastAPI(title='Opendoor X Sentiment Monitor', version='0.1.0')
    app.include_router(api_router)

    @app.middleware('http')
    async def count_requests(request: Request, call_next):  # type: ignore[override]
        response = await call_next(request)
        request_counter.labels(path=str(request.url.path)).inc()
        return response

    @app.get('/metrics')
    async def metrics() -> PlainTextResponse:
        return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()


__all__ = ['app', 'create_app']
