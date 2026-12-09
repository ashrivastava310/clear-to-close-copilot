"""Risk endpoints. Thin: validate, call one use case, map to the response schema."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from clear_to_close.api.dependencies import (
    get_briefing,
    get_order_dossier,
    get_risk_queue,
    get_score_open_orders,
    get_simulate_what_if,
)
from clear_to_close.api.schemas.problem import ProblemDetail
from clear_to_close.api.schemas.risk import (
    BriefingResponse,
    Cause,
    DossierResponse,
    FactorResponse,
    QueueItemResponse,
    RecommendationResponse,
    ScoringRunResponse,
    Tier,
    TimelineResponse,
    WhatIfRequest,
    WhatIfResponse,
    WorkItemResponse,
)
from clear_to_close.api.security import Authenticated
from clear_to_close.application.use_cases.risk import (
    GetBriefing,
    GetOrderDossier,
    GetRiskQueue,
    ScoreOpenOrders,
    SimulateWhatIf,
)
from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.risk import RiskTier
from clear_to_close.domain.scoring import RiskFactor

router = APIRouter(
    tags=["risk"],
    responses={
        401: {"model": ProblemDetail, "description": "Missing or invalid API key"},
        503: {"model": ProblemDetail, "description": "No trained model yet"},
    },
)
OrderNumber = Annotated[str, Path(pattern=r"^CTC-\d{5}$", examples=["CTC-05001"])]


def _factors(factors: tuple[RiskFactor, ...]) -> list[FactorResponse]:
    return [
        FactorResponse(
            feature=f.feature,
            description=f.description,
            points=round(f.points, 2),
            resolution=f.resolution,
        )
        for f in factors
    ]


@router.get("/briefing", summary="Morning briefing numbers")
def briefing(
    _actor: Authenticated, use_case: Annotated[GetBriefing, Depends(get_briefing)]
) -> BriefingResponse:
    """Counts by tier, urgent high-risk orders and the leading cause."""
    return BriefingResponse.model_validate(use_case.execute(), from_attributes=True)


@router.get("/orders", summary="Risk queue of open orders")
def risk_queue(
    _actor: Authenticated,
    use_case: Annotated[GetRiskQueue, Depends(get_risk_queue)],
    tier: Annotated[Tier | None, Query()] = None,
    cause: Annotated[Cause | None, Query()] = None,
) -> list[QueueItemResponse]:
    """Open orders, riskiest per remaining day first."""
    items = use_case.execute(RiskTier(tier) if tier else None, DelayCause(cause) if cause else None)
    return [QueueItemResponse.model_validate(i, from_attributes=True) for i in items]


@router.get(
    "/orders/{order_number}",
    summary="Order dossier",
    responses={404: {"model": ProblemDetail, "description": "Order not found"}},
)
def order_dossier(
    _actor: Authenticated,
    order_number: OrderNumber,
    use_case: Annotated[GetOrderDossier, Depends(get_order_dossier)],
) -> DossierResponse:
    """Score, ledger, timeline, open work and next steps for one order."""
    d = use_case.execute(order_number)
    return DossierResponse(
        summary=QueueItemResponse.model_validate(d.summary, from_attributes=True),
        opened_at=d.opened_at,
        base_rate=d.base_rate,
        factors=_factors(d.factors),
        timeline=[TimelineResponse(status=t.status, entered_at=t.entered_at) for t in d.timeline],
        work_items=[
            WorkItemResponse(
                category=w.category.value,
                description=w.description,
                opened_at=w.opened_at,
                cleared_at=w.cleared_at,
                is_open=w.is_open,
            )
            for w in d.work_items
        ],
        recommendations=[
            RecommendationResponse(title=r.title, detail=r.detail, resolution=r.resolution)
            for r in d.recommendations
        ],
        model_version=d.model_version,
        scored_at=d.scored_at,
    )


@router.post(
    "/orders/{order_number}/what-if",
    summary="Risk if some issues were resolved",
    responses={404: {"model": ProblemDetail, "description": "Order not found"}},
)
def what_if(
    _actor: Authenticated,
    order_number: OrderNumber,
    body: WhatIfRequest,
    use_case: Annotated[SimulateWhatIf, Depends(get_simulate_what_if)],
) -> WhatIfResponse:
    """Re-scores the order with the chosen issues resolved. Nothing is saved."""
    r = use_case.execute(order_number, list(body.resolve))
    return WhatIfResponse(
        order_number=r.order_number,
        resolved=list(r.resolved),
        before=r.before,
        after=r.after,
        tier_after=r.tier_after.value,
        factors_after=_factors(r.factors_after),
    )


@router.post("/scoring/run", summary="Score all open orders now")
def run_scoring(
    _actor: Authenticated, use_case: Annotated[ScoreOpenOrders, Depends(get_score_open_orders)]
) -> ScoringRunResponse:
    """Reloads the active model and re-scores every open order."""
    scored, version = use_case.execute(reload_model=True)
    return ScoringRunResponse(scored=scored, model_version=version)
