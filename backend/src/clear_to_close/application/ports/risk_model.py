"""Risk model port (ADR-0003: the score comes from ML only)."""

from __future__ import annotations

from typing import Protocol

from clear_to_close.domain.features import OrderFeatures
from clear_to_close.domain.scoring import RiskAssessment


class RiskModel(Protocol):
    """A trained model that scores one order."""

    @property
    def version(self) -> str:
        """Version of the model artifacts."""
        ...

    def assess(self, features: OrderFeatures) -> RiskAssessment:
        """Score one order from its features."""
        ...


class RiskModelProvider(Protocol):
    """Gives the active model; reload() picks up a newly trained one."""

    def current(self) -> RiskModel | None:
        """The active model, or None if none has been trained."""
        ...

    def reload(self) -> None:
        """Load the currently active model version again."""
        ...
