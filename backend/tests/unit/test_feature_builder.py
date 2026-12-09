"""Features only use what was known at the snapshot; labels come from timestamps."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.features import FEATURE_NAMES
from clear_to_close.infrastructure.ml.feature_builder import (
    build_features,
    outcome,
    training_snapshot,
)
from clear_to_close.infrastructure.synthetic.generator import (
    GeneratorConfig,
    SyntheticDataGenerator,
)

DATA = SyntheticDataGenerator(
    GeneratorConfig(seed=5, historical_orders=200, open_orders=5)
).generate()
CLOSED = [o.model for o in DATA.orders if o.delayed is not None]


def test_features_cover_every_feature_name_in_order() -> None:
    order = CLOSED[0]
    features = build_features(order, training_snapshot(order), 3)
    assert tuple(features) == FEATURE_NAMES


def test_work_cleared_after_snapshot_counts_as_open() -> None:
    order = next(o for o in CLOSED if o.conditions)
    condition = order.conditions[0]
    assert condition.cleared_at is not None
    just_before = condition.cleared_at - timedelta(minutes=1)
    just_after = condition.cleared_at + timedelta(minutes=1)
    assert build_features(order, just_before, 3)["open_conditions"] >= 1
    before = build_features(order, just_before, 3)["open_conditions"]
    after = build_features(order, just_after, 3)["open_conditions"]
    assert after == before - 1


def test_outcome_matches_generator_truth() -> None:
    for generated in DATA.orders:
        if generated.delayed is None:
            continue
        delayed, cause = outcome(generated.model)
        assert delayed == generated.delayed
        if delayed:
            assert cause == generated.cause


def test_snapshot_is_5_to_15_days_before_close() -> None:
    for order in CLOSED[:50]:
        lead = (order.scheduled_close_date - training_snapshot(order).date()).days
        assert 5 <= lead <= 15
        assert training_snapshot(order).tzinfo is UTC


def test_outcome_cause_is_a_delay_cause() -> None:
    delayed = [outcome(o) for o in CLOSED if outcome(o)[0]]
    assert {cause for _, cause in delayed} <= set(DelayCause)
    assert datetime.now(UTC)  # keeps UTC import meaningful for readers
