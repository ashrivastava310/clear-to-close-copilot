"""System information (authenticated). Also serves as the reference protected endpoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from clear_to_close.api.dependencies import ServiceInfo, get_service_info
from clear_to_close.api.schemas.problem import ProblemDetail
from clear_to_close.api.schemas.system import SystemInfoResponse
from clear_to_close.api.security import Authenticated

router = APIRouter(
    prefix="/system",
    tags=["system"],
    responses={401: {"model": ProblemDetail, "description": "Missing or invalid API key"}},
)


@router.get("/info", summary="Service information")
def info(
    _actor: Authenticated,
    service: Annotated[ServiceInfo, Depends(get_service_info)],
) -> SystemInfoResponse:
    """Return the service name, version and environment."""
    return SystemInfoResponse(
        name=service.name, version=service.version, environment=service.environment
    )
