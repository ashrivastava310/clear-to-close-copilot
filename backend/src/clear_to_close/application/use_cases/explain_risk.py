"""Explain one order's risk in plain English (ADR-0012).

The risk model decides the score and its drivers (ADR-0003). This use case only gathers those
facts, adds the matching reference notes and asks an engine to put them into words. Results are
cached per order and scoring run, so the page answers instantly after the first request.
"""

from __future__ import annotations

from collections.abc import MutableMapping

from clear_to_close.application.dto import ExplanationRequest, OrderDossier, RiskExplanation
from clear_to_close.application.errors import NotFoundError
from clear_to_close.application.ports import ReferenceLibrary, RiskExplainer
from clear_to_close.application.use_cases.risk import GetOrderDossier

MAX_DRIVERS = 4
MAX_NOTES = 3
MIN_DRIVER_POINTS = 0.5
CD_WINDOW_DAYS = 5
MAX_CACHED = 500
FALLBACK_MARK = "(fallback)"

ExplanationCache = MutableMapping[tuple[str, str], RiskExplanation]


def _topics(dossier: OrderDossier, drivers: tuple[str | None, ...]) -> list[str]:
    """The biggest driver first; Closing Disclosure timing next when closing is near."""
    topics = [key for key in drivers if key]
    topics.append(dossier.summary.cause.value.lower())
    if dossier.summary.days_to_close <= CD_WINDOW_DAYS:
        topics.insert(1, "closing_disclosure")
    return list(dict.fromkeys(topics))


class ExplainOrderRisk:
    """Plain-English reasons an order is at risk, with the reference notes behind them."""

    def __init__(
        self,
        *,
        dossier: GetOrderDossier,
        explainer: RiskExplainer,
        library: ReferenceLibrary,
        cache: ExplanationCache,
        enabled: bool,
    ) -> None:
        self._dossier, self._explainer, self._library = dossier, explainer, library
        self._cache, self._enabled = cache, enabled

    def execute(self, order_number: str) -> RiskExplanation:
        """Raises NotFoundError if the feature is off or the order is unknown."""
        if not self._enabled:
            raise NotFoundError(
                "Risk explanations are turned off. Set CTC_RISK_EXPLANATION_ENABLED=true.",
                code="FEATURE_DISABLED",
            )
        dossier = self._dossier.execute(order_number)
        key = (order_number, dossier.scored_at.isoformat())
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        drivers = tuple(
            f
            for f in sorted(dossier.factors, key=lambda f: -f.points)
            if f.points >= MIN_DRIVER_POINTS
        )[:MAX_DRIVERS]
        s = dossier.summary
        request = ExplanationRequest(
            order_number=s.order_number,
            scheduled_close=s.scheduled_close,
            days_to_close=s.days_to_close,
            probability=s.probability,
            tier=s.tier,
            base_rate=dossier.base_rate,
            cause=s.cause,
            drivers=drivers,
            next_moves=tuple(r.title for r in dossier.recommendations),
            notes=self._library.find(
                _topics(dossier, tuple(f.resolution for f in drivers)), MAX_NOTES
            ),
        )
        explanation = self._explainer.explain(request)
        if FALLBACK_MARK not in explanation.engine:  # retry the model next time
            if len(self._cache) >= MAX_CACHED:
                self._cache.clear()
            self._cache[key] = explanation
        return explanation
