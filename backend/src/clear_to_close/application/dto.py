"""Read models returned by use cases. Plain data, no behaviour."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.recommendations import Recommendation
from clear_to_close.domain.risk import RiskTier
from clear_to_close.domain.scoring import RiskFactor


@dataclass(frozen=True, slots=True)
class QueueItem:
    """One open order in the risk queue."""

    order_number: str
    property_address: str
    loan_type: str
    loan_purpose: str
    loan_amount: Decimal
    processor: str
    scheduled_close: date
    days_to_close: int
    current_status: str
    probability: float
    tier: RiskTier
    cause: DelayCause
    cause_confidence: float
    top_reason: str


@dataclass(frozen=True, slots=True)
class Briefing:
    """Numbers for the morning briefing headline."""

    as_of: datetime
    open_orders: int
    high: int
    medium: int
    low: int
    high_closing_within_5_days: int
    high_loan_volume: Decimal
    top_cause: DelayCause | None
    top_cause_high_count: int
    model_version: str | None
    scored_at: datetime | None


@dataclass(frozen=True, slots=True)
class TimelineEntry:
    """One status the order passed through."""

    status: str
    entered_at: datetime


@dataclass(frozen=True, slots=True)
class WorkItem:
    """A piece of work that has to clear before closing."""

    category: DelayCause
    description: str
    opened_at: datetime
    cleared_at: datetime | None

    @property
    def is_open(self) -> bool:
        """True while the item is outstanding."""
        return self.cleared_at is None


@dataclass(frozen=True, slots=True)
class OrderDossier:
    """Everything the order detail screen shows."""

    summary: QueueItem
    opened_at: datetime
    base_rate: float
    factors: tuple[RiskFactor, ...]
    timeline: tuple[TimelineEntry, ...]
    work_items: tuple[WorkItem, ...]
    recommendations: tuple[Recommendation, ...]
    model_version: str
    scored_at: datetime


@dataclass(frozen=True, slots=True)
class WhatIfResult:
    """Risk before and after assuming some issues are resolved."""

    order_number: str
    resolved: tuple[str, ...]
    before: float
    after: float
    tier_after: RiskTier
    factors_after: tuple[RiskFactor, ...]
