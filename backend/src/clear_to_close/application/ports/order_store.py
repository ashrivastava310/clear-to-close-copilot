"""Order data port: what the use cases need to read and write."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from clear_to_close.application.dto import OrderDossier, QueueItem
from clear_to_close.domain.features import OrderFeatures
from clear_to_close.domain.scoring import RiskAssessment


class OrderStore(Protocol):
    """Reads open orders and stores their risk assessments."""

    def open_order_features(self, as_of: datetime) -> list[tuple[int, OrderFeatures]]:
        """(order id, features) for every open order, as known at `as_of`."""
        ...

    def order_features(self, order_number: str, as_of: datetime) -> OrderFeatures | None:
        """Features of one open order, or None if it does not exist."""
        ...

    def save_assessments(
        self, scored: Sequence[tuple[int, RiskAssessment]], scored_at: datetime
    ) -> None:
        """Store one scoring run."""
        ...

    def risk_queue(self, as_of: datetime) -> list[QueueItem]:
        """Latest assessment of every open order."""
        ...

    def dossier(self, order_number: str, as_of: datetime) -> OrderDossier | None:
        """Detail for one order, or None if it does not exist or was never scored."""
        ...

    def latest_scoring(self) -> tuple[str, datetime] | None:
        """(model version, time) of the most recent scoring run."""
        ...
