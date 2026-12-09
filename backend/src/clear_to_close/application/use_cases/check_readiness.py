"""Readiness check: verifies every dependency the service needs."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass

from clear_to_close.application.errors import ExternalServiceError
from clear_to_close.application.ports import Clock, HealthProbe

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class DependencyStatus:
    """Health of one dependency."""

    name: str
    healthy: bool


@dataclass(frozen=True, slots=True)
class ReadinessReport:
    """Overall readiness of the service."""

    ready: bool
    checked_at_iso: str
    dependencies: tuple[DependencyStatus, ...]


class CheckReadiness:
    """Runs every health probe and reports which dependencies are usable."""

    def __init__(self, probes: Sequence[HealthProbe], clock: Clock) -> None:
        self._probes = tuple(probes)
        self._clock = clock

    def execute(self) -> ReadinessReport:
        """Check all dependencies. Never raises for an unhealthy dependency."""
        statuses: list[DependencyStatus] = []
        for probe in self._probes:
            try:
                probe.check()
                statuses.append(DependencyStatus(name=probe.name, healthy=True))
            except ExternalServiceError as error:
                logger.warning(
                    "Dependency unhealthy",
                    extra={"dependency": probe.name, "error_code": error.code},
                )
                statuses.append(DependencyStatus(name=probe.name, healthy=False))
        return ReadinessReport(
            ready=all(s.healthy for s in statuses),
            checked_at_iso=self._clock.now().isoformat(),
            dependencies=tuple(statuses),
        )
