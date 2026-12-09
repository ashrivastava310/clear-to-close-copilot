"""CheckReadiness use case, with fake probes."""

from __future__ import annotations

from clear_to_close.application.errors import ExternalServiceError
from clear_to_close.application.use_cases.check_readiness import CheckReadiness
from tests.conftest import FixedClock


class HealthyProbe:
    name = "healthy"

    def check(self) -> None:
        return None


class BrokenProbe:
    name = "broken"

    def check(self) -> None:
        raise ExternalServiceError("down", code="DOWN")


def test_check_readiness_all_healthy_is_ready() -> None:
    report = CheckReadiness([HealthyProbe()], FixedClock()).execute()
    assert report.ready is True
    assert report.dependencies[0].healthy is True
    assert report.checked_at_iso.startswith("2026-12-12T09:00")


def test_check_readiness_one_broken_is_not_ready() -> None:
    report = CheckReadiness([HealthyProbe(), BrokenProbe()], FixedClock()).execute()
    assert report.ready is False
    assert [d.healthy for d in report.dependencies] == [True, False]


def test_check_readiness_no_probes_is_ready() -> None:
    assert CheckReadiness([], FixedClock()).execute().ready is True
