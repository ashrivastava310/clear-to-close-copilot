"""Liveness and readiness endpoints (public, no authentication)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from clear_to_close.api.dependencies import get_check_readiness
from clear_to_close.api.schemas.health import (
    DependencyHealth,
    LivenessResponse,
    ReadinessResponse,
)
from clear_to_close.application.use_cases.check_readiness import CheckReadiness

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", summary="Process is running")
def live() -> LivenessResponse:
    """Return 200 while the process can serve requests."""
    return LivenessResponse()


@router.get(
    "/ready",
    summary="Dependencies are available",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ReadinessResponse}},
)
def ready(
    response: Response,
    use_case: Annotated[CheckReadiness, Depends(get_check_readiness)],
) -> ReadinessResponse:
    """Return 200 when every dependency is healthy, otherwise 503."""
    report = use_case.execute()
    if not report.ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(
        ready=report.ready,
        checked_at=report.checked_at_iso,
        dependencies=[
            DependencyHealth(name=d.name, healthy=d.healthy) for d in report.dependencies
        ],
    )
