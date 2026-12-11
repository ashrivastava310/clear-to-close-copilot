"""Risk explanation (ADR-0012): reference notes, engines and the use case, with fakes."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest

from clear_to_close.application.dto import (
    ExplanationRequest,
    OrderDossier,
    QueueItem,
    RiskExplanation,
)
from clear_to_close.application.errors import NotFoundError
from clear_to_close.application.use_cases.explain_risk import ExplainOrderRisk
from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.recommendations import PLAYBOOK, Recommendation
from clear_to_close.domain.risk import RiskTier
from clear_to_close.domain.scoring import RiskFactor
from clear_to_close.infrastructure.assistant.explanation import (
    FallbackRiskExplainer,
    LlmRiskExplainer,
    OfflineRiskExplainer,
    allowed_percents,
    tidy,
)
from clear_to_close.infrastructure.assistant.llm_client import LlmError
from clear_to_close.infrastructure.knowledge.library import (
    NOTES_FILE,
    KeywordReferenceLibrary,
    parse_notes,
)
from tests.unit.test_llm_engines import FakeLlm

LIBRARY = KeywordReferenceLibrary()
DRIVERS = (
    RiskFactor("payoff_received", 0, "Payoff statement not received", 14.2, "payoff"),
    RiskFactor("open_conditions", 3, "Open lender conditions: 3", 9.0, "conditions"),
    RiskFactor("county_backlog_days", 6, "County recording backlog: 6 days", 0.8),
)
REQUEST = ExplanationRequest(
    order_number="CTC-05001",
    scheduled_close=date(2026, 12, 15),
    days_to_close=4,
    probability=0.72,
    tier=RiskTier.HIGH,
    base_rate=0.18,
    cause=DelayCause.TITLE,
    drivers=DRIVERS,
    next_moves=("Chase the payoff statement", "Clear lender conditions"),
    notes=LIBRARY.find(["payoff", "conditions", "closing_disclosure"], 3),
)


# ------------------------------------------------------------------ reference notes


def test_notes_file_parses_with_unique_keys_titles_and_sources() -> None:
    notes = [n for n, _ in parse_notes(NOTES_FILE.read_text(encoding="utf-8"))]
    keys = [n.key for n in notes]
    assert len(keys) == len(set(keys)) >= 8
    assert all(n.title and n.source and len(n.text) > 80 for n in notes)


def test_every_playbook_action_has_a_reference_note() -> None:
    for key in PLAYBOOK:
        assert LIBRARY.find([key], 1)[0].key == key


def test_find_keeps_topic_order_skips_duplicates_and_respects_limit() -> None:
    found = LIBRARY.find(["payoff", "payoff", "title", "closing_disclosure"], 3)
    assert [n.key for n in found] == ["payoff", "title_requirements", "closing_disclosure"]
    assert len(LIBRARY.find(["payoff", "liens", "vesting", "documents"], 2)) == 2
    assert LIBRARY.find(["no-such-topic"], 3) == ()


# ------------------------------------------------------------------ engines


def test_offline_explanation_uses_only_the_models_numbers() -> None:
    e = OfflineRiskExplainer().explain(REQUEST)
    assert e.engine == "offline"
    assert "72%" in e.summary
    assert "18%" in e.summary
    assert "Payoff statement not received (+14 pts)" in e.summary
    assert "title work" in e.summary
    assert e.next_step.startswith("Start with: Chase the payoff statement.")
    assert "Closing Disclosure" in e.next_step  # 4 days out and the note was found
    assert e.sources == REQUEST.notes


def test_offline_explanation_with_no_drivers_or_moves() -> None:
    quiet = ExplanationRequest(
        "CTC-05002",
        date(2026, 12, 30),
        19,
        0.1,
        RiskTier.LOW,
        0.18,
        DelayCause.DOCUMENTS,
        (),
        (),
        (),
    )
    e = OfflineRiskExplainer().explain(quiet)
    assert "No single open issue stands out." in e.summary
    assert e.next_step == "Nothing outstanding stands out: keep the order moving."


def _reply(**overrides: Any) -> dict[str, Any]:
    reply: dict[str, Any] = {
        "summary": "CTC-05001 has a 72% chance of slipping, mainly the missing payoff.",
        "next_step": "Chase the payoff statement today; servicers have seven business days.",
        "sources": ["payoff"],
    }
    return reply | overrides


def test_llm_explanation_is_grounded_and_cites_used_notes() -> None:
    llm = FakeLlm(_reply())
    e = LlmRiskExplainer(llm).explain(REQUEST)
    assert e.engine == "fake-model"
    assert [n.key for n in e.sources] == ["payoff"]
    system, user = llm.prompts[0]
    assert "never change" in system
    assert '"risk_percent": 72' in user
    assert '<note key="payoff"' in user


@pytest.mark.parametrize(
    "bad",
    [
        _reply(summary="CTC-05001 has a 95% chance of slipping because of the payoff."),
        _reply(next_step="ok"),
        {"summary": "missing next step entirely, which is not allowed here"},
        _reply(next_step="Follow the title requirements note."),
    ],
)
def test_llm_explanation_rejects_invented_numbers_and_bad_shapes(bad: dict[str, Any]) -> None:
    with pytest.raises(LlmError):
        LlmRiskExplainer(FakeLlm(bad)).explain(REQUEST)


def test_percentages_from_notes_are_allowed() -> None:
    assert {72.0, 18.0} <= allowed_percents(REQUEST)
    with_tolerance = replace(REQUEST, notes=LIBRARY.find(["fee_tolerance"], 1))
    assert 10.0 in allowed_percents(with_tolerance)


def test_fallback_answers_offline_when_the_model_fails() -> None:
    explainer = FallbackRiskExplainer(
        LlmRiskExplainer(FakeLlm(LlmError("down"))), OfflineRiskExplainer()
    )
    e = explainer.explain(REQUEST)
    assert e.engine == "offline (fallback)"
    assert "72%" in e.summary


# ------------------------------------------------------------------ use case


AS_OF = datetime(2026, 12, 11, 8, tzinfo=UTC)
ITEM = QueueItem(
    "CTC-05001",
    "1 Oak St",
    "FHA",
    "PURCHASE",
    Decimal(300000),
    "Dana",
    date(2026, 12, 15),
    4,
    "CURATIVE",
    0.72,
    RiskTier.HIGH,
    DelayCause.TITLE,
    0.6,
    "Payoff statement not received",
)
DOSSIER = OrderDossier(
    ITEM,
    AS_OF,
    0.18,
    (*DRIVERS, RiskFactor("x", 1, "Helps", -3.0)),
    (),
    (),
    (Recommendation("Chase the payoff statement", "d", "payoff"),),
    "v1",
    AS_OF,
)


class FakeDossier:
    def execute(self, order_number: str) -> OrderDossier:
        if order_number != "CTC-05001":
            raise NotFoundError("nope", code="ORDER_NOT_FOUND")
        return DOSSIER


class CountingExplainer:
    def __init__(self, engine: str = "fake") -> None:
        self.engine = engine
        self.requests: list[ExplanationRequest] = []

    def explain(self, request: ExplanationRequest) -> RiskExplanation:
        self.requests.append(request)
        return RiskExplanation(request.order_number, "s", "n", request.notes, self.engine)


def _use_case(explainer: CountingExplainer, *, enabled: bool = True) -> ExplainOrderRisk:
    return ExplainOrderRisk(
        dossier=FakeDossier(),  # type: ignore[arg-type]
        explainer=explainer,
        library=LIBRARY,
        cache={},
        enabled=enabled,
    )


def test_use_case_is_off_unless_enabled() -> None:
    explainer = CountingExplainer()
    with pytest.raises(NotFoundError) as caught:
        _use_case(explainer, enabled=False).execute("CTC-05001")
    assert caught.value.code == "FEATURE_DISABLED"
    assert explainer.requests == []


def test_use_case_passes_model_facts_positive_drivers_and_notes() -> None:
    explainer = CountingExplainer()
    _use_case(explainer).execute("CTC-05001")
    request = explainer.requests[0]
    assert request.probability == 0.72
    assert [f.feature for f in request.drivers] == [
        "payoff_received",
        "open_conditions",
        "county_backlog_days",
    ]
    assert request.next_moves == ("Chase the payoff statement",)
    # 4 days to close: Closing Disclosure timing comes right after the biggest driver.
    assert [n.key for n in request.notes] == ["payoff", "closing_disclosure", "conditions"]


def test_use_case_caches_per_scoring_run_but_not_fallbacks() -> None:
    explainer = CountingExplainer()
    use_case = _use_case(explainer)
    use_case.execute("CTC-05001")
    use_case.execute("CTC-05001")
    assert len(explainer.requests) == 1

    fallback = CountingExplainer("offline (fallback)")
    use_case = _use_case(fallback)
    use_case.execute("CTC-05001")
    use_case.execute("CTC-05001")
    assert len(fallback.requests) == 2


def test_use_case_unknown_order_is_not_found() -> None:
    with pytest.raises(NotFoundError):
        _use_case(CountingExplainer()).execute("CTC-09999")


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        (
            "Clear open title requirements by addressing the oldest items first, as noted in "
            "the title_requirements note, and ensure all liens are resolved.",
            "Clear open title requirements by addressing the oldest items first, and ensure "
            "all liens are resolved.",
        ),
        (
            "Work oldest first, as advised in the title_requirements note.",
            "Work oldest first.",
        ),
        ("Request the payoff per the reference notes.", "Request the payoff."),
        ("Check closing_disclosure timing.", "Check closing disclosure timing."),
        ("Chase the payoff today.", "Chase the payoff today."),
        ("Nothing to tidy here.", "Nothing to tidy here."),
        (
            "Clear requirements oldest first. Apply the tip from the title requirements note to "
            "prioritize them.",
            "Clear requirements oldest first.",
        ),
    ],
)
def test_tidy_removes_asides_about_the_notes(raw: str, clean: str) -> None:
    assert tidy(raw, REQUEST.notes + LIBRARY.find(["payoff"], 1)) == clean
