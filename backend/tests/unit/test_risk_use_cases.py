"""Risk use cases with fake ports: no database, no model files."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal

import pytest

from clear_to_close.application.dto import OrderDossier, QueueItem
from clear_to_close.application.errors import ExternalServiceError, InvalidInputError, NotFoundError
from clear_to_close.application.use_cases.risk import (
    GetBriefing,
    GetOrderDossier,
    GetRiskQueue,
    ScoreOpenOrders,
    SimulateWhatIf,
)
from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.features import FEATURE_NAMES, OrderFeatures
from clear_to_close.domain.risk import DelayProbability, RiskTier
from clear_to_close.domain.scoring import RiskAssessment, RiskFactor
from tests.conftest import FixedClock


def _item(number: str, p: float, days: int, cause: DelayCause = DelayCause.TITLE) -> QueueItem:
    return QueueItem(
        number,
        "1 Main St",
        "FHA",
        "PURCHASE",
        Decimal(300_000),
        "Dana",
        date(2026, 12, 20),
        days,
        "CURATIVE",
        p,
        DelayProbability(p).tier(),
        cause,
        0.7,
        "reason",
    )


class FakeModel:
    version = "test"

    def assess(self, features: OrderFeatures) -> RiskAssessment:
        p = 0.2 + 0.6 * features["payoff_outstanding"]
        factor = RiskFactor(
            "payoff_outstanding", features["payoff_outstanding"], "Payoff", p * 100 - 20, "payoff"
        )
        return RiskAssessment(DelayProbability(p), 0.2, DelayCause.TITLE, 0.8, (factor,), "test")


class FakeModels:
    def __init__(self, model: FakeModel | None) -> None:
        self.model, self.reloaded = model, False

    def current(self) -> FakeModel | None:
        return self.model

    def reload(self) -> None:
        self.reloaded = True


class FakeStore:
    def __init__(self) -> None:
        self.saved: list[tuple[int, RiskAssessment]] = []
        self.items = [
            _item("CTC-00001", 0.8, 2),
            _item("CTC-00002", 0.9, 12),
            _item("CTC-00003", 0.4, 3, DelayCause.TAXES),
            _item("CTC-00004", 0.1, 5),
        ]

    def open_order_features(self, as_of: datetime) -> list[tuple[int, OrderFeatures]]:
        return [(1, dict.fromkeys(FEATURE_NAMES, 1.0)), (2, dict.fromkeys(FEATURE_NAMES, 0.0))]

    def order_features(self, order_number: str, as_of: datetime) -> OrderFeatures | None:
        return dict.fromkeys(FEATURE_NAMES, 1.0) if order_number == "CTC-00001" else None

    def save_assessments(
        self, scored: Sequence[tuple[int, RiskAssessment]], scored_at: datetime
    ) -> None:
        self.saved = list(scored)

    def risk_queue(self, as_of: datetime) -> list[QueueItem]:
        return self.items

    def dossier(self, order_number: str, as_of: datetime) -> OrderDossier | None:
        if order_number != "CTC-00001":
            return None
        factors = (RiskFactor("payoff_outstanding", 1, "Payoff", 40.0, "payoff"),)
        return OrderDossier(self.items[0], as_of, 0.2, factors, (), (), (), "test", as_of)

    def latest_scoring(self) -> tuple[str, datetime] | None:
        return ("test", FixedClock().now())


def test_score_open_orders_scores_every_open_order() -> None:
    store, models = FakeStore(), FakeModels(FakeModel())
    count, version = ScoreOpenOrders(store, models, FixedClock()).execute(reload_model=True)
    assert (count, version) == (2, "test")
    assert models.reloaded
    assert [round(a.probability.value, 2) for _, a in store.saved] == [0.8, 0.2]


def test_scoring_without_model_raises_service_error() -> None:
    with pytest.raises(ExternalServiceError) as error:
        ScoreOpenOrders(FakeStore(), FakeModels(None), FixedClock()).execute()
    assert error.value.code == "MODEL_NOT_TRAINED"


def test_queue_ranks_by_risk_per_remaining_day_and_filters() -> None:
    use_case = GetRiskQueue(FakeStore(), FixedClock())
    assert [i.order_number for i in use_case.execute()][:2] == ["CTC-00001", "CTC-00003"]
    assert [i.order_number for i in use_case.execute(tier=RiskTier.HIGH)] == [
        "CTC-00001",
        "CTC-00002",
    ]
    assert [i.order_number for i in use_case.execute(cause=DelayCause.TAXES)] == ["CTC-00003"]


def test_briefing_counts_tiers_and_urgent_high_risk() -> None:
    b = GetBriefing(FakeStore(), FixedClock()).execute()
    assert (b.open_orders, b.high, b.medium, b.low) == (4, 2, 1, 1)
    assert b.high_closing_within_5_days == 1
    assert b.high_loan_volume == Decimal(600_000)
    assert (b.top_cause, b.top_cause_high_count) == (DelayCause.TITLE, 2)


def test_dossier_adds_recommendations_and_404s() -> None:
    use_case = GetOrderDossier(FakeStore(), FixedClock())
    assert [r.resolution for r in use_case.execute("CTC-00001").recommendations] == ["payoff"]
    with pytest.raises(NotFoundError):
        use_case.execute("CTC-99999")


def test_what_if_lowers_risk_when_payoff_resolved() -> None:
    result = SimulateWhatIf(FakeStore(), FakeModels(FakeModel()), FixedClock()).execute(
        "CTC-00001", ["payoff"]
    )
    assert result.before == pytest.approx(0.8)
    assert result.after == pytest.approx(0.2)
    assert result.tier_after is RiskTier.LOW


def test_what_if_rejects_unknown_resolution() -> None:
    with pytest.raises(InvalidInputError):
        SimulateWhatIf(FakeStore(), FakeModels(FakeModel()), FixedClock()).execute(
            "CTC-00001", ["magic"]
        )
