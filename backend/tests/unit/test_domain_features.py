"""Feature descriptions, what-if resolutions and recommendations."""

from __future__ import annotations

import pytest

from clear_to_close.domain.features import FEATURE_NAMES, RESOLUTIONS, apply_resolutions, describe
from clear_to_close.domain.recommendations import recommend
from clear_to_close.domain.scoring import RiskFactor


def test_yes_no_features_read_naturally() -> None:
    assert describe("in_curative", 0) == "Not in title curative"
    assert describe("payoff_outstanding", 1) == "Payoff statement not received"


def test_counts_and_days_show_units() -> None:
    assert describe("open_conditions", 3) == "Open lender conditions: 3"
    assert describe("payoff_wait_days", 1) == "Waiting for payoff: 1 day"


def test_every_resolution_targets_known_features() -> None:
    for resolution in RESOLUTIONS.values():
        assert set(resolution.sets) <= set(FEATURE_NAMES)


def test_apply_resolutions_changes_only_named_features() -> None:
    features = dict.fromkeys(FEATURE_NAMES, 2.0)
    changed = apply_resolutions(features, ["payoff"])
    assert changed["payoff_outstanding"] == 0
    assert changed["open_conditions"] == 2.0
    assert features["payoff_outstanding"] == 2.0  # original untouched


def test_unknown_resolution_raises_key_error() -> None:
    with pytest.raises(KeyError):
        apply_resolutions({}, ["teleport"])


def test_recommend_orders_by_points_and_dedupes() -> None:
    factors = (
        RiskFactor("open_conditions", 3, "", 6.0, "conditions"),
        RiskFactor("payoff_outstanding", 1, "", 18.0, "payoff"),
        RiskFactor("payoff_wait_days", 8, "", 4.0, "payoff"),
        RiskFactor("is_fha", 1, "", 3.0, None),
        RiskFactor("vesting_mismatch", 0, "", -2.0, "vesting"),
        # These add risk but nothing is outstanding, so they must not be recommended.
        RiskFactor("pending_conditions", 0, "", 5.0, "conditions"),
        RiskFactor("documents_outstanding", 0, "", 9.0, "documents"),
    )
    keys = [r.resolution for r in recommend(factors)]
    assert keys == ["payoff", "conditions"]
