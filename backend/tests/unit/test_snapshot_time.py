"""generate_data --as-of: 'today' builds the open orders around the start of the UTC day."""

from datetime import UTC, datetime

import pytest

from clear_to_close.cli.generate_data import snapshot_time

NOW = datetime(2026, 12, 19, 4, 31, 27, 500, tzinfo=UTC)


@pytest.mark.parametrize("value", ["today", "now", " TODAY "])
def test_today_is_the_start_of_the_utc_day(value: str) -> None:
    assert snapshot_time(value, NOW) == datetime(2026, 12, 19, tzinfo=UTC)


def test_every_refresh_on_the_same_day_gets_the_same_snapshot() -> None:
    morning = datetime(2026, 12, 19, 0, 5, tzinfo=UTC)
    evening = datetime(2026, 12, 19, 23, 55, tzinfo=UTC)
    assert snapshot_time("today", morning) == snapshot_time("today", evening)


def test_a_date_is_eight_in_the_morning_utc() -> None:
    assert snapshot_time("2026-12-11") == datetime(2026, 12, 11, 8, 0, tzinfo=UTC)


def test_a_bad_value_is_refused() -> None:
    with pytest.raises(ValueError):
        snapshot_time("next week")
