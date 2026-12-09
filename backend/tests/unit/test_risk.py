"""Risk value objects."""

from __future__ import annotations

import pytest

from clear_to_close.domain.errors import DomainValidationError
from clear_to_close.domain.risk import DelayProbability, RiskThresholds, RiskTier


@pytest.mark.parametrize(
    ("probability", "expected"),
    [
        (0.0, RiskTier.LOW),
        (0.299, RiskTier.LOW),
        (0.30, RiskTier.MEDIUM),
        (0.599, RiskTier.MEDIUM),
        (0.60, RiskTier.HIGH),
        (1.0, RiskTier.HIGH),
    ],
)
def test_delay_probability_tier_uses_default_thresholds(
    probability: float, expected: RiskTier
) -> None:
    assert DelayProbability(probability).tier() is expected


def test_delay_probability_tier_respects_custom_thresholds() -> None:
    thresholds = RiskThresholds(medium_from=0.2, high_from=0.5)
    assert DelayProbability(0.25).tier(thresholds) is RiskTier.MEDIUM


@pytest.mark.parametrize("value", [-0.01, 1.01])
def test_delay_probability_out_of_range_raises(value: float) -> None:
    with pytest.raises(DomainValidationError) as error:
        DelayProbability(value)
    assert error.value.code == "INVALID_PROBABILITY"


@pytest.mark.parametrize(("medium", "high"), [(0.6, 0.3), (0.0, 0.5), (0.3, 1.0)])
def test_risk_thresholds_invalid_order_raises(medium: float, high: float) -> None:
    with pytest.raises(DomainValidationError):
        RiskThresholds(medium_from=medium, high_from=high)


def test_delay_probability_percent_rounds() -> None:
    assert DelayProbability(0.786).percent == 79
