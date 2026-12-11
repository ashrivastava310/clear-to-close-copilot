"""Insights API contract (Phase 6). All figures come from synthetic data."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel

from clear_to_close.api.schemas.risk import Cause


class RateRowResponse(BaseModel):
    """Closed orders in one group and how many closed late."""

    label: str
    orders: int
    delayed: int
    delay_rate: float


class CauseShareResponse(BaseModel):
    """How many late closings one cause explains."""

    cause: Cause
    orders: int
    share: float


class DelayHistoryResponse(BaseModel):
    """Where delays came from in closed orders."""

    closed_orders: int
    delayed_orders: int
    delay_rate: float
    causes: list[CauseShareResponse]
    by_loan_type: list[RateRowResponse]
    by_county: list[RateRowResponse]
    by_processor: list[RateRowResponse]


class CalibrationBinResponse(BaseModel):
    """What the model said versus what happened, for one score band of held-out orders."""

    low: float
    high: float
    orders: int
    predicted: float
    actual: float


class DriverShareResponse(BaseModel):
    """One feature's share of what drives the model overall."""

    feature: str
    label: str
    share: float


class ModelQualityResponse(BaseModel):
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
    calibration: list[CalibrationBinResponse]
    drivers: list[DriverShareResponse]


class WeekRiskResponse(BaseModel):
    """Open orders scheduled to close in one week."""

    week_start: date
    high: int
    medium: int
    low: int
    expected_delays: float


class ProcessorLoadResponse(BaseModel):
    """One processor's open orders."""

    processor: str
    open_orders: int
    high: int
    medium: int
    low: int
    average_risk: float
    historical_delay_rate: float | None


class InsightsResponse(BaseModel):
    """Everything the Insights page shows."""

    as_of: datetime
    history: DelayHistoryResponse
    model: ModelQualityResponse | None
    pipeline: list[WeekRiskResponse]
    processors: list[ProcessorLoadResponse]
