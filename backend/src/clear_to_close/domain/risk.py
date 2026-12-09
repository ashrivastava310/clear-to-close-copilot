"""Risk value objects: probability and tier."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from clear_to_close.domain.errors import DomainValidationError


class RiskTier(StrEnum):
    """Operational risk band shown to users."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


@dataclass(frozen=True, slots=True)
class RiskThresholds:
    """Probability cut-offs between tiers. Tuned after model training."""

    medium_from: float = 0.30
    high_from: float = 0.60

    def __post_init__(self) -> None:
        if not 0.0 < self.medium_from < self.high_from < 1.0:
            raise DomainValidationError(
                "Risk thresholds must satisfy 0 < medium_from < high_from < 1.",
                code="INVALID_RISK_THRESHOLDS",
            )


DEFAULT_THRESHOLDS = RiskThresholds()


@dataclass(frozen=True, slots=True)
class DelayProbability:
    """Probability, between 0 and 1, that an order misses its closing date."""

    value: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.value <= 1.0:
            raise DomainValidationError(
                f"Delay probability must be between 0 and 1, got {self.value}.",
                code="INVALID_PROBABILITY",
            )

    def tier(self, thresholds: RiskThresholds = DEFAULT_THRESHOLDS) -> RiskTier:
        """Map the probability to a risk tier."""
        if self.value >= thresholds.high_from:
            return RiskTier.HIGH
        if self.value >= thresholds.medium_from:
            return RiskTier.MEDIUM
        return RiskTier.LOW

    @property
    def percent(self) -> int:
        """Probability as a whole-number percentage for display."""
        return round(self.value * 100)
