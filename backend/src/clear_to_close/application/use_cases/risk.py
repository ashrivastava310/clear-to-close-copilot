"""Use cases for scoring orders and reading risk: score, queue, briefing, dossier, what-if."""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import replace
from decimal import Decimal

from clear_to_close.application.dto import Briefing, OrderDossier, QueueItem, WhatIfResult
from clear_to_close.application.errors import ExternalServiceError, InvalidInputError, NotFoundError
from clear_to_close.application.ports import Clock, OrderStore, RiskModel, RiskModelProvider
from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.features import RESOLUTIONS, apply_resolutions
from clear_to_close.domain.recommendations import recommend
from clear_to_close.domain.risk import RiskTier

logger = logging.getLogger(__name__)
SOON_DAYS = 5


def _require_model(provider: RiskModelProvider) -> RiskModel:
    model = provider.current()
    if model is None:
        raise ExternalServiceError(
            "No trained model yet. Run: python -m clear_to_close.cli.train_models",
            code="MODEL_NOT_TRAINED",
        )
    return model


class ScoreOpenOrders:
    """Scores every open order with the active model and stores the results."""

    def __init__(self, store: OrderStore, models: RiskModelProvider, clock: Clock) -> None:
        self._store, self._models, self._clock = store, models, clock

    def execute(self, *, reload_model: bool = False) -> tuple[int, str]:
        """Returns (orders scored, model version)."""
        if reload_model:
            self._models.reload()
        model = _require_model(self._models)
        now = self._clock.now()
        scored = [
            (order_id, model.assess(f)) for order_id, f in self._store.open_order_features(now)
        ]
        self._store.save_assessments(scored, now)
        logger.info(
            "Open orders scored", extra={"orders": len(scored), "model_version": model.version}
        )
        return len(scored), model.version


class GetRiskQueue:
    """Open orders ranked by risk and urgency, optionally filtered."""

    def __init__(self, store: OrderStore, clock: Clock) -> None:
        self._store, self._clock = store, clock

    def execute(
        self, tier: RiskTier | None = None, cause: DelayCause | None = None
    ) -> list[QueueItem]:
        """Highest probability per remaining day first."""
        items = self._store.risk_queue(self._clock.now())
        items = [
            i
            for i in items
            if (tier is None or i.tier is tier) and (cause is None or i.cause is cause)
        ]
        return sorted(items, key=lambda i: -i.probability / (max(i.days_to_close, 0) + 2))


class GetBriefing:
    """The numbers behind the morning briefing headline."""

    def __init__(self, store: OrderStore, clock: Clock) -> None:
        self._store, self._clock = store, clock

    def execute(self) -> Briefing:
        """Counts by tier, urgent high-risk orders and the leading cause among them."""
        items = self._store.risk_queue(self._clock.now())
        high = [i for i in items if i.tier is RiskTier.HIGH]
        causes = Counter(i.cause for i in high)
        top = causes.most_common(1)[0] if causes else None
        latest = self._store.latest_scoring()
        return Briefing(
            as_of=self._clock.now(),
            open_orders=len(items),
            high=len(high),
            medium=sum(i.tier is RiskTier.MEDIUM for i in items),
            low=sum(i.tier is RiskTier.LOW for i in items),
            high_closing_within_5_days=sum(i.days_to_close <= SOON_DAYS for i in high),
            high_loan_volume=sum((i.loan_amount for i in high), Decimal(0)),
            top_cause=top[0] if top else None,
            top_cause_high_count=top[1] if top else 0,
            model_version=latest[0] if latest else None,
            scored_at=latest[1] if latest else None,
        )


class GetOrderDossier:
    """Everything about one order, with recommended next steps."""

    def __init__(self, store: OrderStore, clock: Clock) -> None:
        self._store, self._clock = store, clock

    def execute(self, order_number: str) -> OrderDossier:
        """Raises NotFoundError if the order is unknown or not scored yet."""
        dossier = self._store.dossier(order_number, self._clock.now())
        if dossier is None:
            raise NotFoundError(f"Order {order_number} was not found.", code="ORDER_NOT_FOUND")
        return replace(dossier, recommendations=recommend(dossier.factors))


class SimulateWhatIf:
    """Re-scores one order as if some issues were resolved. Nothing is stored."""

    def __init__(self, store: OrderStore, models: RiskModelProvider, clock: Clock) -> None:
        self._store, self._models, self._clock = store, models, clock

    def execute(self, order_number: str, resolve: list[str]) -> WhatIfResult:
        """Compare the current score with the score after the chosen resolutions."""
        unknown = [key for key in resolve if key not in RESOLUTIONS]
        if unknown:
            raise InvalidInputError(
                f"Unknown resolutions: {', '.join(unknown)}.", code="UNKNOWN_RESOLUTION"
            )
        model = _require_model(self._models)
        features = self._store.order_features(order_number, self._clock.now())
        if features is None:
            raise NotFoundError(f"Order {order_number} was not found.", code="ORDER_NOT_FOUND")
        before = model.assess(features)
        after = model.assess(apply_resolutions(features, resolve))
        return WhatIfResult(
            order_number=order_number,
            resolved=tuple(resolve),
            before=before.probability.value,
            after=after.probability.value,
            tier_after=after.tier(),
            factors_after=after.factors,
        )


__all__ = ["GetBriefing", "GetOrderDossier", "GetRiskQueue", "ScoreOpenOrders", "SimulateWhatIf"]
