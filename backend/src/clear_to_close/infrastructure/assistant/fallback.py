"""Wrappers that answer with the offline engine whenever the LLM engine fails (ADR-0010)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import replace

from clear_to_close.application.dto import (
    Briefing,
    CopilotAnswer,
    DraftRequest,
    EmailDraft,
    QueueItem,
    TitleReading,
)
from clear_to_close.application.ports import CopilotAnswerer, EmailDrafter, TitleCommitmentReader
from clear_to_close.infrastructure.assistant.llm_client import LlmError

logger = logging.getLogger(__name__)
FALLBACK_SUFFIX = " (fallback)"


def _log(capability: str, exc: LlmError) -> None:
    logger.warning(
        "LLM engine failed; using offline engine",
        extra={"capability": capability, "error": str(exc)},
    )


class FallbackTitleReader:
    """LLM first, offline rules if it fails."""

    def __init__(self, primary: TitleCommitmentReader, fallback: TitleCommitmentReader) -> None:
        self._primary, self._fallback = primary, fallback

    def read(self, text: str) -> TitleReading:
        """Items from whichever engine succeeds."""
        try:
            return self._primary.read(text)
        except LlmError as exc:
            _log("title_reader", exc)
            result = self._fallback.read(text)
            return replace(result, engine=result.engine + FALLBACK_SUFFIX)


class FallbackEmailDrafter:
    """LLM first, templates if it fails."""

    def __init__(self, primary: EmailDrafter, fallback: EmailDrafter) -> None:
        self._primary, self._fallback = primary, fallback

    def draft(self, request: DraftRequest) -> EmailDraft:
        """A draft from whichever engine succeeds."""
        try:
            return self._primary.draft(request)
        except LlmError as exc:
            _log("email_drafter", exc)
            result = self._fallback.draft(request)
            return replace(result, engine=result.engine + FALLBACK_SUFFIX)


class FallbackCopilot:
    """LLM first, rule-based answers if it fails."""

    def __init__(self, primary: CopilotAnswerer, fallback: CopilotAnswerer) -> None:
        self._primary, self._fallback = primary, fallback

    def answer(
        self, question: str, orders: Sequence[QueueItem], briefing: Briefing
    ) -> CopilotAnswer:
        """An answer from whichever engine succeeds."""
        try:
            return self._primary.answer(question, orders, briefing)
        except LlmError as exc:
            _log("copilot", exc)
            result = self._fallback.answer(question, orders, briefing)
            return replace(result, engine=result.engine + FALLBACK_SUFFIX)
