"""Health probe port used by the readiness check."""

from __future__ import annotations

from typing import Protocol


class HealthProbe(Protocol):
    """A dependency that can report whether it is usable."""

    @property
    def name(self) -> str:
        """Short, stable name of the dependency (for example ``database``)."""
        ...

    def check(self) -> None:
        """Return normally when healthy; raise ExternalServiceError otherwise."""
        ...
