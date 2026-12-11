"""Port for the Insights page: history of closed orders and the active model's test results."""

from __future__ import annotations

from typing import Protocol

from clear_to_close.application.dto import DelayHistory, ModelQuality


class AnalyticsStore(Protocol):
    """Read-only aggregates over closed orders and model versions."""

    def delay_history(self) -> DelayHistory:
        """Delay rates and causes from closed orders."""
        ...

    def model_quality(self) -> ModelQuality | None:
        """Held-out results of the active delay model, or None before training."""
        ...
