"""AI assistant ports (ADR-0010). Each capability has an offline and an LLM implementation."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from clear_to_close.application.dto import (
    Briefing,
    CopilotAnswer,
    DraftRequest,
    EmailDraft,
    QueueItem,
    TitleReading,
)


class TitleCommitmentReader(Protocol):
    """Reads requirements, exceptions and liens out of commitment text."""

    def read(self, text: str) -> TitleReading:
        """Items found in the text. The text is untrusted input."""
        ...


class EmailDrafter(Protocol):
    """Writes a follow-up email for one recommended action."""

    def draft(self, request: DraftRequest) -> EmailDraft:
        """A draft for the processor to review."""
        ...


class CopilotAnswerer(Protocol):
    """Answers questions about open orders using only the data it is given."""

    def answer(
        self, question: str, orders: Sequence[QueueItem], briefing: Briefing
    ) -> CopilotAnswer:
        """An answer that cites order numbers from `orders` only."""
        ...
