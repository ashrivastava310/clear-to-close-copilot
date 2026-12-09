"""Risk API contract: briefing, queue, dossier, what-if, scoring runs."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Tier = Literal["LOW", "MEDIUM", "HIGH"]
Cause = Literal["TITLE", "CONDITIONS", "TAXES", "DOCUMENTS"]
ResolutionKey = Literal[
    "payoff", "vesting", "title_requirements", "liens", "tax_cert", "conditions", "documents"
]


class BriefingResponse(BaseModel):
    """Numbers for the morning briefing."""

    as_of: datetime
    open_orders: int
    high: int
    medium: int
    low: int
    high_closing_within_5_days: int
    high_loan_volume: Decimal
    top_cause: Cause | None
    top_cause_high_count: int
    model_version: str | None
    scored_at: datetime | None


class QueueItemResponse(BaseModel):
    """One order in the risk queue."""

    order_number: str
    property_address: str
    loan_type: str
    loan_purpose: str
    loan_amount: Decimal
    processor: str
    scheduled_close: date
    days_to_close: int
    current_status: str
    probability: float = Field(ge=0, le=1)
    tier: Tier
    cause: Cause
    cause_confidence: float = Field(ge=0, le=1)
    top_reason: str


class FactorResponse(BaseModel):
    """One ledger line. `points` are percentage points of delay risk."""

    feature: str
    description: str
    points: float
    resolution: ResolutionKey | None


class TimelineResponse(BaseModel):
    """One status in the order's history."""

    status: str
    entered_at: datetime


class WorkItemResponse(BaseModel):
    """A piece of work that must clear before closing."""

    category: Cause
    description: str
    opened_at: datetime
    cleared_at: datetime | None
    is_open: bool


class RecommendationResponse(BaseModel):
    """A suggested next step."""

    title: str
    detail: str
    resolution: ResolutionKey


class DossierResponse(BaseModel):
    """Everything the order detail screen shows."""

    summary: QueueItemResponse
    opened_at: datetime
    base_rate: float
    factors: list[FactorResponse]
    timeline: list[TimelineResponse]
    work_items: list[WorkItemResponse]
    recommendations: list[RecommendationResponse]
    model_version: str
    scored_at: datetime


class WhatIfRequest(BaseModel):
    """Issues to assume resolved."""

    resolve: list[ResolutionKey] = Field(min_length=1, max_length=7)


class WhatIfResponse(BaseModel):
    """Risk before and after."""

    order_number: str
    resolved: list[ResolutionKey]
    before: float
    after: float
    tier_after: Tier
    factors_after: list[FactorResponse]


class ScoringRunResponse(BaseModel):
    """Result of a scoring run."""

    scored: int
    model_version: str
