"""The result of scoring one order: probability, tier, likely cause and the factors behind it."""

from __future__ import annotations

from dataclasses import dataclass

from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.risk import (
    DEFAULT_THRESHOLDS,
    DelayProbability,
    RiskThresholds,
    RiskTier,
)


@dataclass(frozen=True, slots=True)
class RiskFactor:
    """One line of the risk ledger. `points` are percentage points added to the risk."""

    feature: str
    value: float
    description: str
    points: float
    resolution: str | None = None


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    """Model output for one order.

    The ledger reads: base_rate + sum(factor.points) == probability (within rounding).
    """

    probability: DelayProbability
    base_rate: float
    cause: DelayCause
    cause_confidence: float
    factors: tuple[RiskFactor, ...]
    model_version: str

    def tier(self, thresholds: RiskThresholds = DEFAULT_THRESHOLDS) -> RiskTier:
        """Risk tier for this probability."""
        return self.probability.tier(thresholds)
