"""Insights (Phase 6): pipeline weeks, processor loads, calibration bins and caching."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal

import numpy as np

from clear_to_close.application.dto import DelayHistory, ModelQuality, QueueItem, RateRow
from clear_to_close.application.use_cases.insights import (
    GetInsights,
    pipeline,
    processor_loads,
    week_start,
)
from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.risk import RiskTier
from clear_to_close.infrastructure.clock import FixedClock
from clear_to_close.infrastructure.ml.training import calibration_bins

TODAY = date(2026, 12, 10)  # a Thursday
ITEM = QueueItem(
    "CTC-1",
    "1 Oak St",
    "FHA",
    "PURCHASE",
    Decimal(1),
    "Dana",
    TODAY,
    0,
    "CURATIVE",
    0.8,
    RiskTier.HIGH,
    DelayCause.TITLE,
    0.5,
    "x",
)


def _item(close: date, tier: RiskTier, p: float, processor: str = "Dana") -> QueueItem:
    return replace(ITEM, scheduled_close=close, tier=tier, probability=p, processor=processor)


def test_week_start_is_monday() -> None:
    assert week_start(TODAY) == date(2026, 12, 7)
    assert week_start(date(2026, 12, 7)) == date(2026, 12, 7)


def test_pipeline_groups_by_week_and_counts_overdue_in_this_week() -> None:
    items = [
        _item(date(2026, 12, 1), RiskTier.HIGH, 0.9),  # overdue
        _item(date(2026, 12, 11), RiskTier.MEDIUM, 0.4),
        _item(date(2026, 12, 15), RiskTier.LOW, 0.1),
        _item(date(2027, 3, 1), RiskTier.HIGH, 0.9),  # beyond six weeks
    ]
    weeks = pipeline(items, TODAY)
    assert len(weeks) == 6
    assert weeks[0].week_start == date(2026, 12, 7)
    assert (weeks[0].high, weeks[0].medium, weeks[0].low) == (1, 1, 0)
    assert round(weeks[0].expected_delays, 2) == 1.3
    assert (weeks[1].low, weeks[1].high) == (1, 0)
    assert sum(w.high + w.medium + w.low for w in weeks) == 3


def test_processor_loads_rank_by_high_risk_and_join_history() -> None:
    items = [
        _item(TODAY, RiskTier.LOW, 0.1, "Ann"),
        _item(TODAY, RiskTier.HIGH, 0.9, "Ben"),
        _item(TODAY, RiskTier.HIGH, 0.7, "Ben"),
    ]
    loads = processor_loads(items, {"Ben": 0.3})
    assert [p.processor for p in loads] == ["Ben", "Ann"]
    assert (loads[0].open_orders, loads[0].high, round(loads[0].average_risk, 2)) == (2, 2, 0.8)
    assert loads[0].historical_delay_rate == 0.3
    assert loads[1].historical_delay_rate is None


def test_calibration_bins_cover_scores_including_one() -> None:
    y = np.array([0, 0, 1, 1, 1])
    scores = np.array([0.05, 0.15, 0.6, 0.9, 1.0])
    bins = calibration_bins(y, scores)
    assert sum(b["orders"] for b in bins) == 5
    top = bins[-1]
    assert (top["low"], top["high"], top["orders"], top["actual"]) == (0.7, 1.0, 2.0, 1.0)


class FakeAnalytics:
    def __init__(self) -> None:
        self.calls = 0

    def delay_history(self) -> DelayHistory:
        self.calls += 1
        return DelayHistory(10, 3, ((DelayCause.TITLE, 3),), (), (), (RateRow("Dana", 10, 3),))

    def model_quality(self) -> ModelQuality | None:
        return None


class FakeOrders:
    def __init__(self) -> None:
        self.scoring = ("v1", datetime(2026, 12, 10, tzinfo=UTC))

    def risk_queue(self, as_of: datetime) -> list[QueueItem]:
        return [ITEM]

    def latest_scoring(self) -> tuple[str, datetime] | None:
        return self.scoring


def test_insights_are_cached_until_the_next_scoring_run() -> None:
    analytics, orders = FakeAnalytics(), FakeOrders()
    use_case = GetInsights(
        analytics=analytics,
        orders=orders,  # type: ignore[arg-type]
        clock=FixedClock(datetime(2026, 12, 10, 8, tzinfo=UTC)),
        cache={},
    )
    first = use_case.execute()
    assert use_case.execute() is first
    assert analytics.calls == 1
    assert first.processors[0].historical_delay_rate == 0.3

    orders.scoring = ("v1", datetime(2026, 12, 10, 9, tzinfo=UTC))
    use_case.execute()
    assert analytics.calls == 2
