"""Assistant use cases with fake ports."""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from clear_to_close.application.dto import Briefing, CopilotAnswer, QueueItem
from clear_to_close.application.errors import InvalidInputError
from clear_to_close.application.use_cases.assistant import AskCopilot, _safe_file_name
from tests.unit.test_offline_assistant import BRIEFING, ORDERS


class _Queue:
    def execute(self) -> list[QueueItem]:
        return list(ORDERS)


class _Briefing:
    def execute(self) -> Briefing:
        return BRIEFING


class _Answerer:
    def answer(
        self, question: str, orders: Sequence[QueueItem], briefing: Briefing
    ) -> CopilotAnswer:
        return CopilotAnswer(question, ("CTC-05001", "CTC-99999", "CTC-05001"), "fake")


def _ask() -> AskCopilot:
    return AskCopilot(_Queue(), _Briefing(), _Answerer())  # type: ignore[arg-type]


def test_ask_drops_orders_that_do_not_exist_and_duplicates() -> None:
    answer = _ask().execute("  which   orders?  ")
    assert answer.order_numbers == ("CTC-05001",)
    assert answer.answer == "which orders?"


@pytest.mark.parametrize("question", ["", " ", "x" * 501])
def test_ask_rejects_empty_or_long_questions(question: str) -> None:
    with pytest.raises(InvalidInputError):
        _ask().execute(question)


@pytest.mark.parametrize(
    ("raw", "safe"),
    [
        ("../../etc/passwd.txt", "passwd.txt"),
        ("C:\\Users\\x\\commitment.pdf", "commitment.pdf"),
        ("bad\x00name.txt", "badname.txt"),
        ("", "upload"),
    ],
)
def test_safe_file_name(raw: str, safe: str) -> None:
    assert _safe_file_name(raw) == safe


def test_draft_lists_open_work_behind_the_action() -> None:
    from datetime import UTC, datetime  # noqa: PLC0415

    from clear_to_close.application.dto import OrderDossier, WorkItem  # noqa: PLC0415
    from clear_to_close.application.use_cases.assistant import _open_issues  # noqa: PLC0415
    from clear_to_close.domain.enums import DelayCause  # noqa: PLC0415

    t = datetime(2026, 12, 11, tzinfo=UTC)
    work = (
        WorkItem(DelayCause.TITLE, "Spousal joinder.", t.replace(day=1), None),
        WorkItem(DelayCause.TITLE, "New affidavit", t, None),
        WorkItem(DelayCause.TITLE, "Payoff statement", t.replace(day=5), None),
        WorkItem(DelayCause.TITLE, "Survey", t.replace(day=2), t),
        WorkItem(DelayCause.TAXES, "Tax certificate", t.replace(day=3), None),
    )
    dossier = OrderDossier(ORDERS[0], t, 0.1, (), (), work, (), "v1", t)
    assert _open_issues(dossier, "title_requirements") == (
        "Spousal joinder (open 10 days)",
        "New affidavit (added today)",
    )
    assert _open_issues(dossier, "payoff") == ("Payoff statement (open 6 days)",)
    assert _open_issues(dossier, "tax_cert") == ("Tax certificate (open 8 days)",)
