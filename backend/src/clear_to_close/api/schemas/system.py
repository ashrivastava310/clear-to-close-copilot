"""System information response."""

from __future__ import annotations

from pydantic import BaseModel


class SystemInfoResponse(BaseModel):
    """Non-sensitive information about the running service."""

    name: str
    version: str
    environment: str
    synthetic_data_only: bool = True
