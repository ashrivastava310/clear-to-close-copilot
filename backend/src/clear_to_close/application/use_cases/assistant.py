"""AI assistant use cases (ADR-0010): read a title commitment, draft a follow-up, ask the Copilot.

The engines behind these are ports. The use cases own validation, persistence, re-scoring and
the rule that answers may only refer to orders that exist.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable
from datetime import timedelta
from pathlib import PurePath

from clear_to_close.application.dto import (
    CommitmentFacts,
    CopilotAnswer,
    DraftRequest,
    EmailDraft,
    OrderDossier,
    TitleReadResult,
)
from clear_to_close.application.errors import InvalidInputError, NotFoundError
from clear_to_close.application.ports import (
    Clock,
    CopilotAnswerer,
    DocumentTextReader,
    EmailDrafter,
    FileStorage,
    OrderStore,
    RiskModelProvider,
    StoredUpload,
    TitleCommitmentReader,
    TitleStore,
)
from clear_to_close.application.use_cases.risk import GetBriefing, GetOrderDossier, GetRiskQueue
from clear_to_close.domain.enums import DelayCause, TitleItemType
from clear_to_close.domain.recommendations import PLAYBOOK

logger = logging.getLogger(__name__)

ALLOWED_SUFFIXES = frozenset({".txt", ".pdf"})
MAX_TEXT_CHARS = 60_000
MAX_FILE_NAME = 255
MAX_QUESTION_CHARS = 500
MIN_QUESTION_CHARS = 2


def _not_found(order_number: str) -> NotFoundError:
    return NotFoundError(f"Order {order_number} was not found.", code="ORDER_NOT_FOUND")


def _safe_file_name(name: str) -> str:
    """The base name only, without directories or control characters."""
    base = PurePath(name.replace("\\", "/")).name
    cleaned = "".join(ch for ch in base if ch.isprintable()).strip()
    return cleaned[-MAX_FILE_NAME:] or "upload"


class ReadTitleCommitment:
    """Stores an uploaded commitment, extracts its items onto the order and re-scores it."""

    def __init__(
        self,
        *,
        titles: TitleStore,
        orders: OrderStore,
        models: RiskModelProvider,
        files: FileStorage,
        text_reader: DocumentTextReader,
        reader: TitleCommitmentReader,
        clock: Clock,
        max_bytes: int,
    ) -> None:
        self._titles, self._orders, self._models = titles, orders, models
        self._files, self._text, self._reader = files, text_reader, reader
        self._clock, self._max_bytes = clock, max_bytes

    def _validate(self, file_name: str, content: bytes) -> tuple[str, str]:
        name = _safe_file_name(file_name)
        suffix = PurePath(name).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise InvalidInputError(
                "Upload a .txt or .pdf title commitment.", code="UNSUPPORTED_FILE_TYPE"
            )
        if not content:
            raise InvalidInputError("The file is empty.", code="EMPTY_FILE")
        if len(content) > self._max_bytes:
            raise InvalidInputError(
                f"The file is larger than {self._max_bytes // (1024 * 1024)} MB.",
                code="FILE_TOO_LARGE",
            )
        if suffix == ".pdf" and not content.startswith(b"%PDF-"):
            raise InvalidInputError("The file is not a valid PDF.", code="INVALID_PDF")
        return name, suffix

    def _probability(self, order_number: str) -> float | None:
        model = self._models.current()
        features = self._orders.order_features(order_number, self._clock.now())
        if model is None or features is None:
            return None
        return model.assess(features).probability.value

    def execute(
        self, order_number: str, file_name: str, content: bytes, actor: str
    ) -> TitleReadResult:
        """Raises NotFoundError for unknown orders and InvalidInputError for bad files."""
        order_id = self._titles.order_id(order_number)
        if order_id is None:
            raise _not_found(order_number)
        name, suffix = self._validate(file_name, content)
        text = self._text.text_of(content, suffix).strip()
        if not text:
            raise InvalidInputError(
                "No text could be read from the file. Scanned images are not supported.",
                code="NO_TEXT",
            )

        before = self._probability(order_number)
        reading = self._reader.read(text[:MAX_TEXT_CHARS])
        upload = StoredUpload(
            original_file_name=name,
            stored_file_name=self._files.save(content, suffix),
            sha256=hashlib.sha256(content).hexdigest(),
            size_bytes=len(content),
        )
        now = self._clock.now()
        # Part II exceptions are recorded with the document but are not work to clear.
        actionable = [i for i in reading.items if i.item_type is not TitleItemType.EXCEPTION]
        document_id, new_items = self._titles.save_reading(
            order_id, upload, actionable, engine=reading.engine, at=now, actor=actor
        )

        after: float | None = None
        model = self._models.current()
        features = self._orders.order_features(order_number, now)
        if model is not None and features is not None:
            assessment = model.assess(features)
            self._orders.save_assessments([(order_id, assessment)], now)
            after = assessment.probability.value

        logger.info(
            "Title commitment read",
            extra={
                "order_number": order_number,
                "items": len(reading.items),
                "new_items": new_items,
                "engine": reading.engine,
            },
        )
        return TitleReadResult(
            order_number=order_number,
            document_id=document_id,
            file_name=name,
            items=reading.items,
            new_items=new_items,
            engine=reading.engine,
            probability_before=before,
            probability_after=after,
        )


class GetSampleCommitment:
    """A synthetic commitment for an order, for demos of the title reader."""

    def __init__(self, titles: TitleStore, render: Callable[[CommitmentFacts], str]) -> None:
        self._titles, self._render = titles, render

    def execute(self, order_number: str) -> str:
        """Plain-text commitment, clearly marked synthetic."""
        facts = self._titles.commitment_facts(order_number)
        if facts is None:
            raise _not_found(order_number)
        return self._render(facts)


_CATEGORY_FOR_ACTION = {
    "payoff": DelayCause.TITLE,
    "vesting": DelayCause.TITLE,
    "title_requirements": DelayCause.TITLE,
    "liens": DelayCause.TITLE,
    "tax_cert": DelayCause.TAXES,
    "conditions": DelayCause.CONDITIONS,
    "documents": DelayCause.DOCUMENTS,
}
_PAYOFF_ITEM = "Payoff statement"
MAX_ISSUES = 6


def _open_issues(dossier: OrderDossier, resolution: str) -> tuple[str, ...]:
    """The order's open work items behind one action, oldest first, with their age."""
    category = _CATEGORY_FOR_ACTION[resolution]
    items = [
        w
        for w in dossier.work_items
        if w.is_open
        and w.category is category
        and ((w.description == _PAYOFF_ITEM) == (resolution == "payoff"))
    ]
    items.sort(key=lambda w: w.opened_at)
    return tuple(
        f"{w.description.rstrip('.')} ({_age(dossier.scored_at - w.opened_at)})"
        for w in items[:MAX_ISSUES]
    )


def _age(open_for: timedelta) -> str:
    days = max(round(open_for.total_seconds() / 86_400), 0)
    if days == 0:
        return "added today"
    return "open 1 day" if days == 1 else f"open {days} days"


class DraftActionEmail:
    """Drafts a follow-up email for one of an order's recommended actions. Never sends it."""

    def __init__(
        self,
        dossiers: GetOrderDossier,
        drafter: EmailDrafter,
        quick_drafter: EmailDrafter | None = None,
    ) -> None:
        self._dossiers, self._drafter = dossiers, drafter
        self._quick = quick_drafter or drafter

    def execute(self, order_number: str, resolution: str, *, quick: bool = False) -> EmailDraft:
        """Raises InvalidInputError for an unknown action key. ``quick`` uses the template."""
        if resolution not in PLAYBOOK:
            raise InvalidInputError(f"Unknown action: {resolution}.", code="UNKNOWN_ACTION")
        dossier = self._dossiers.execute(order_number)
        summary = dossier.summary
        issues = _open_issues(dossier, resolution)
        request = DraftRequest(
            order_number=summary.order_number,
            property_address=summary.property_address,
            scheduled_close=summary.scheduled_close,
            days_to_close=summary.days_to_close,
            processor=summary.processor,
            resolution=resolution,
            action_title=PLAYBOOK[resolution][0],
            issues=issues,
        )
        return (self._quick if quick else self._drafter).draft(request)


class AskCopilot:
    """Answers a question about open orders, citing only orders that exist."""

    def __init__(
        self, queue: GetRiskQueue, briefing: GetBriefing, answerer: CopilotAnswerer
    ) -> None:
        self._queue, self._briefing, self._answerer = queue, briefing, answerer

    def execute(self, question: str) -> CopilotAnswer:
        """Raises InvalidInputError for empty or over-long questions."""
        cleaned = " ".join(question.split())
        if len(cleaned) < MIN_QUESTION_CHARS:
            raise InvalidInputError("Ask a question about your orders.", code="EMPTY_QUESTION")
        if len(cleaned) > MAX_QUESTION_CHARS:
            raise InvalidInputError(
                f"Keep questions under {MAX_QUESTION_CHARS} characters.", code="QUESTION_TOO_LONG"
            )
        orders = self._queue.execute()
        answer = self._answerer.answer(cleaned, orders, self._briefing.execute())
        known = {o.order_number for o in orders}
        cited = tuple(dict.fromkeys(n for n in answer.order_numbers if n in known))
        return CopilotAnswer(answer=answer.answer, order_numbers=cited, engine=answer.engine)


__all__ = ["AskCopilot", "DraftActionEmail", "GetSampleCommitment", "ReadTitleCommitment"]
