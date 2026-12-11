"""Application factory and ASGI entry point.

Run with (from backend/):
    uvicorn clear_to_close.api.main:create_app --factory --reload --port 8000

A factory is used instead of a module-level ``app`` so importing this module never reads
settings or opens a database; tests build their own app with ``create_app(...)``.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from clear_to_close import __version__
from clear_to_close.api.dependencies import Container
from clear_to_close.api.errors import register_error_handlers
from clear_to_close.api.middleware import (
    REQUEST_ID_HEADER,
    RequestContextMiddleware,
    SecurityHeadersMiddleware,
)
from clear_to_close.api.routers import assistant, health, insights, risk, system
from clear_to_close.api.schemas.problem import ProblemDetail
from clear_to_close.infrastructure.config import Settings
from clear_to_close.infrastructure.logging import configure_logging

logger = logging.getLogger(__name__)

API_V1_PREFIX = "/api/v1"


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    """Build a fully configured application. Tests pass their own settings or container."""
    settings = settings or (container.settings if container else Settings())
    configure_logging(settings)
    container = container or Container.build(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Starting %s",
            settings.app_name,
            extra={"version": __version__, "environment": settings.environment.value},
        )
        yield
        container.close()
        logger.info("Stopped %s", settings.app_name)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Closing-risk prediction for mortgage operations. Synthetic data only.",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
        responses={500: {"model": ProblemDetail, "description": "Unexpected error"}},
    )
    app.state.container = container

    # Middleware runs in reverse order of registration: CORS is outermost.
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-API-Key", REQUEST_ID_HEADER],
        expose_headers=[REQUEST_ID_HEADER],
    )

    register_error_handlers(app)

    app.include_router(health.router)
    api_v1 = APIRouter(prefix=API_V1_PREFIX)
    api_v1.include_router(system.router)
    api_v1.include_router(risk.router)
    api_v1.include_router(assistant.router)
    api_v1.include_router(insights.router)
    app.include_router(api_v1)
    return app
