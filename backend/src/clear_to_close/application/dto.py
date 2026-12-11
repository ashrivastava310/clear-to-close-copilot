"""Read models returned by use cases. Plain data, no behaviour."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from clear_to_close.domain.enums import DelayCause, TitleItemType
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


# ------------------------------------------------------------------ AI features (ADR-0010)


@dataclass(frozen=True, slots=True)
class ExtractedTitleItem:
    """One item an engine read from a title commitment."""

    item_type: TitleItemType
    description: str
    amount: Decimal | None = None


@dataclass(frozen=True, slots=True)
class TitleReading:
    """What an engine found in one commitment."""

    items: tuple[ExtractedTitleItem, ...]
    engine: str


@dataclass(frozen=True, slots=True)
class TitleReadResult:
    """Outcome of reading a commitment for an order."""

    order_number: str
    document_id: int
    file_name: str
    items: tuple[ExtractedTitleItem, ...]
    new_items: int
    engine: str
    probability_before: float | None
    probability_after: float | None


@dataclass(frozen=True, slots=True)
class DraftRequest:
    """Facts an engine needs to draft one follow-up email."""

    order_number: str
    property_address: str
    scheduled_close: date
    days_to_close: int
    processor: str
    resolution: str
    action_title: str
    issues: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class EmailDraft:
    """A follow-up email for the processor to review. Never sent by the system."""

    recipient: str
    subject: str
    body: str
    engine: str


@dataclass(frozen=True, slots=True)
class CopilotAnswer:
    """An answer grounded in the open-order data, with the orders it refers to."""

    answer: str
    order_numbers: tuple[str, ...]
    engine: str


@dataclass(frozen=True, slots=True)
class CommitmentFacts:
    """Order facts used to render a synthetic sample commitment."""

    order_number: str
    property_address: str
    county: str
    state: str
    loan_amount: Decimal
    loan_purpose: str
    open_items: tuple[tuple[TitleItemType, str], ...]


# ------------------------------------------------------------------ Risk explanation (ADR-0012)


@dataclass(frozen=True, slots=True)
class ReferenceNote:
    """A short, approved piece of mortgage reference knowledge with where it comes from."""

    key: str
    title: str
    source: str
    text: str


@dataclass(frozen=True, slots=True)
class ExplanationRequest:
    """Facts an engine may use to explain one order's risk. Scores come from the risk model."""

    order_number: str
    scheduled_close: date
    days_to_close: int
    probability: float
    tier: RiskTier
    base_rate: float
    cause: DelayCause
    drivers: tuple[RiskFactor, ...]
    next_moves: tuple[str, ...]
    notes: tuple[ReferenceNote, ...]


@dataclass(frozen=True, slots=True)
class RiskExplanation:
    """Plain-English reasons an order is at risk, and the first thing to do about it."""

    order_number: str
    summary: str
    next_step: str
    sources: tuple[ReferenceNote, ...]
    engine: str


# ------------------------------------------------------------------ Insights (Phase 6)


@dataclass(frozen=True, slots=True)
class RateRow:
    """Closed orders in one group and the share of them that closed late."""

    label: str
    orders: int
    delayed: int

    @property
    def delay_rate(self) -> float:
        """Share of the group's orders that closed late."""
        return self.delayed / self.orders if self.orders else 0.0


@dataclass(frozen=True, slots=True)
class DelayHistory:
    """What closed (synthetic) orders tell us about where delays come from."""

    closed_orders: int
    delayed_orders: int
    causes: tuple[tuple[DelayCause, int], ...]
    by_loan_type: tuple[RateRow, ...]
    by_county: tuple[RateRow, ...]
    by_processor: tuple[RateRow, ...]


@dataclass(frozen=True, slots=True)
class CalibrationBin:
    """Held-out orders in one score band: what the model said versus what happened."""

    low: float
    high: float
    orders: int
    predicted: float
    actual: float


@dataclass(frozen=True, slots=True)
class DriverShare:
    """How much one feature drives the model overall."""

    feature: str
    label: str
    share: float


@dataclass(frozen=True, slots=True)
class ModelQuality:
    """The active delay model's held-out test results."""

    version: str
    trained_at: datetime
    training_orders: int
    test_orders: int
    auc: float
    precision_top_20pct: float
    brier: float
    base_delay_rate: float
    cause_accuracy: float | None
    cause_baseline: float | None
    calibration: tuple[CalibrationBin, ...]
    drivers: tuple[DriverShare, ...]


@dataclass(frozen=True, slots=True)
class WeekRisk:
    """Open orders scheduled to close in one week, by risk tier."""

    week_start: date
    high: int
    medium: int
    low: int
    expected_delays: float


@dataclass(frozen=True, slots=True)
class ProcessorLoad:
    """One processor's open orders and how risky they are."""

    processor: str
    open_orders: int
    high: int
    medium: int
    low: int
    average_risk: float
    historical_delay_rate: float | None


@dataclass(frozen=True, slots=True)
class Insights:
    """Everything the Insights page shows."""

    as_of: datetime
    history: DelayHistory
    model: ModelQuality | None
    pipeline: tuple[WeekRisk, ...]
    processors: tuple[ProcessorLoad, ...]
