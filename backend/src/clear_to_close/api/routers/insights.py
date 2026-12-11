"""Insights endpoint (Phase 6). Thin: call one use case, map to the response schema."""

from __future__ import annotations

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends

from clear_to_close.api.dependencies import get_insights
from clear_to_close.api.schemas.insights import (
    CalibrationBinResponse,
    CauseShareResponse,
    DelayHistoryResponse,
    DriverShareResponse,
    InsightsResponse,
    ModelQualityResponse,
    ProcessorLoadResponse,
    RateRowResponse,
    WeekRiskResponse,
)
from clear_to_close.api.security import Authenticated
from clear_to_close.application.dto import RateRow
from clear_to_close.application.use_cases.insights import GetInsights

router = APIRouter(tags=["insights"])


def _rate(row: RateRow) -> RateRowResponse:
    return RateRowResponse(
        label=row.label, orders=row.orders, delayed=row.delayed, delay_rate=row.delay_rate
    )


@router.get("/insights", summary="Where delays come from, pipeline risk and model quality")
def insights(
    _actor: Authenticated, use_case: Annotated[GetInsights, Depends(get_insights)]
) -> InsightsResponse:
    """Read-only; cached until the next scoring run or the next day."""
    i = use_case.execute()
    h, m = i.history, i.model
    late = max(h.delayed_orders, 1)
    return InsightsResponse(
        as_of=i.as_of,
        history=DelayHistoryResponse(
            closed_orders=h.closed_orders,
            delayed_orders=h.delayed_orders,
            delay_rate=h.delayed_orders / h.closed_orders if h.closed_orders else 0.0,
            causes=[
                CauseShareResponse(cause=c.value, orders=n, share=n / late) for c, n in h.causes
            ],
            by_loan_type=[_rate(r) for r in h.by_loan_type],
            by_county=[_rate(r) for r in h.by_county],
            by_processor=[_rate(r) for r in h.by_processor],
        ),
        model=None
        if m is None
        else ModelQualityResponse(
            **{k: v for k, v in asdict(m).items() if k not in {"calibration", "drivers"}},
            calibration=[CalibrationBinResponse(**asdict(b)) for b in m.calibration],
            drivers=[DriverShareResponse(**asdict(d)) for d in m.drivers],
        ),
        pipeline=[WeekRiskResponse(**asdict(w)) for w in i.pipeline],
        processors=[ProcessorLoadResponse(**asdict(p)) for p in i.processors],
    )
