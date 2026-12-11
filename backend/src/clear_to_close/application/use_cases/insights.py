"""The Insights page (Phase 6): where delays come from, open pipeline risk, model quality and
processor workload.

Read-only. The history query is the heaviest in the app, so results are cached until the next
scoring run or the next day, whichever comes first.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import MutableMapping
from datetime import date, timedelta

from clear_to_close.application.dto import Insights, ProcessorLoad, QueueItem, WeekRisk
from clear_to_close.application.ports import AnalyticsStore, Clock, OrderStore
from clear_to_close.domain.risk import RiskTier

PIPELINE_WEEKS = 6

InsightsCache = MutableMapping[tuple[object, ...], Insights]


def week_start(day: date) -> date:
    """The Monday of the day's week."""
    return day - timedelta(days=day.weekday())


def pipeline(
    items: list[QueueItem], today: date, weeks: int = PIPELINE_WEEKS
) -> tuple[WeekRisk, ...]:
    """Open orders by closing week. Overdue orders count in the current week."""
    first = week_start(today)
    last = first + timedelta(weeks=weeks - 1)
    by_week: dict[date, list[QueueItem]] = defaultdict(list)
    for item in items:
        week = max(week_start(item.scheduled_close), first)
        if week <= last:
            by_week[week].append(item)
    return tuple(
        WeekRisk(
            week_start=week,
            high=sum(i.tier is RiskTier.HIGH for i in group),
            medium=sum(i.tier is RiskTier.MEDIUM for i in group),
            low=sum(i.tier is RiskTier.LOW for i in group),
            expected_delays=sum(i.probability for i in group),
        )
        for week in (first + timedelta(weeks=n) for n in range(weeks))
        for group in [by_week.get(week, [])]
    )


def processor_loads(items: list[QueueItem], history: dict[str, float]) -> tuple[ProcessorLoad, ...]:
    """Open orders per processor, most high-risk orders first."""
    by_processor: dict[str, list[QueueItem]] = defaultdict(list)
    for item in items:
        by_processor[item.processor].append(item)
    loads = [
        ProcessorLoad(
            processor=name,
            open_orders=len(group),
            high=sum(i.tier is RiskTier.HIGH for i in group),
            medium=sum(i.tier is RiskTier.MEDIUM for i in group),
            low=sum(i.tier is RiskTier.LOW for i in group),
            average_risk=sum(i.probability for i in group) / len(group),
            historical_delay_rate=history.get(name),
        )
        for name, group in by_processor.items()
    ]
    return tuple(sorted(loads, key=lambda p: (-p.high, -p.average_risk, p.processor)))


class GetInsights:
    """Builds the Insights page from history, the active model and the latest scores."""

    def __init__(
        self,
        *,
        analytics: AnalyticsStore,
        orders: OrderStore,
        clock: Clock,
        cache: InsightsCache,
    ) -> None:
        self._analytics, self._orders, self._clock, self._cache = analytics, orders, clock, cache

    def execute(self) -> Insights:
        """Cached per scoring run and day."""
        now = self._clock.now()
        key = (self._orders.latest_scoring(), now.date())
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        history = self._analytics.delay_history()
        items = self._orders.risk_queue(now)
        insights = Insights(
            as_of=now,
            history=history,
            model=self._analytics.model_quality(),
            pipeline=pipeline(items, now.date()),
            processors=processor_loads(
                items, {r.label: r.delay_rate for r in history.by_processor}
            ),
        )
        self._cache.clear()  # only the newest result is worth keeping
        self._cache[key] = insights
        return insights
