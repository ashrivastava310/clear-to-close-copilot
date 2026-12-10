"""Ports for the risk explanation (ADR-0012): the engine that writes it and the reference notes."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from clear_to_close.application.dto import ExplanationRequest, ReferenceNote, RiskExplanation


class RiskExplainer(Protocol):
    """Turns an order's risk drivers into a short plain-English explanation."""

    def explain(self, request: ExplanationRequest) -> RiskExplanation:
        """An explanation that uses only the facts and notes in the request."""
        ...


class ReferenceLibrary(Protocol):
    """Approved mortgage reference notes, looked up by topic."""

    def find(self, topics: Sequence[str], limit: int) -> tuple[ReferenceNote, ...]:
        """Notes for the topics, most relevant first, at most ``limit``."""
        ...
