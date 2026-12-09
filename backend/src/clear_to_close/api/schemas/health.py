"""Health check responses."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class LivenessResponse(BaseModel):
    """The process is running."""

    status: Literal["ok"] = "ok"


class DependencyHealth(BaseModel):
    """Health of one dependency."""

    name: str
    healthy: bool


class ReadinessResponse(BaseModel):
    """Whether the service can handle traffic."""

    ready: bool
    checked_at: str
    dependencies: list[DependencyHealth]
