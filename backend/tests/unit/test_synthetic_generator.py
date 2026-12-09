"""Synthetic generator: determinism, realism and the as-of cut-off for open orders."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from clear_to_close.domain.enums import DelayCause, ItemStatus
from clear_to_close.infrastructure.synthetic.generator import (
    GeneratedDataset,
    GeneratorConfig,
    SyntheticDataGenerator,
)

AS_OF = datetime(2026, 12, 11, 8, 0, tzinfo=UTC)
CONFIG = GeneratorConfig(seed=7, historical_orders=1500, open_orders=40, as_of=AS_OF)


@pytest.fixture(scope="module")
def dataset() -> GeneratedDataset:
    return SyntheticDataGenerator(CONFIG).generate()


def test_same_seed_produces_identical_orders() -> None:
    first = SyntheticDataGenerator(CONFIG).generate()
    second = SyntheticDataGenerator(CONFIG).generate()
    key = lambda d: [(o.model.order_number, o.model.loan_amount, o.delayed) for o in d.orders]  # noqa: E731
    assert key(first) == key(second)


def test_every_order_is_synthetic_with_an_address(dataset: GeneratedDataset) -> None:
    assert all(o.model.is_synthetic for o in dataset.orders)
    assert all(o.model.property_address for o in dataset.orders)


def test_delay_rate_is_realistic(dataset: GeneratedDataset) -> None:
    history = [o for o in dataset.orders if o.delayed is not None]
    rate = sum(bool(o.delayed) for o in history) / len(history)
    assert 0.15 <= rate <= 0.40


def test_every_delay_cause_occurs(dataset: GeneratedDataset) -> None:
    causes = {o.cause for o in dataset.orders if o.delayed}
    assert causes == set(DelayCause)


def test_delayed_orders_close_after_schedule(dataset: GeneratedDataset) -> None:
    for o in dataset.orders:
        if o.delayed:
            assert o.model.actual_close_date is not None
            assert o.model.actual_close_date > o.model.scheduled_close_date
            assert o.model.reschedule_count >= 1


def test_open_orders_hold_nothing_after_as_of(dataset: GeneratedDataset) -> None:
    open_orders = [o.model for o in dataset.orders if o.delayed is None]
    assert len(open_orders) == CONFIG.open_orders
    for order in open_orders:
        assert order.actual_close_date is None
        assert order.scheduled_close_date > AS_OF.date()
        assert all(s.entered_at <= AS_OF for s in order.status_history)
        for item in order.title_items:
            assert item.opened_at <= AS_OF
            assert (item.cleared_at is None) == (item.status is ItemStatus.OPEN)
        assert all(c.cleared_at is None or c.cleared_at <= AS_OF for c in order.conditions)
        assert all(d.received_at is None or d.received_at <= AS_OF for d in order.documents)


def test_some_open_orders_still_have_open_work(dataset: GeneratedDataset) -> None:
    open_orders = [o.model for o in dataset.orders if o.delayed is None]
    with_open_work = [
        o
        for o in open_orders
        if any(t.cleared_at is None for t in o.title_items)
        or any(c.cleared_at is None for c in o.conditions)
    ]
    assert len(with_open_work) >= len(open_orders) // 4


def test_clear_times_never_precede_open_times(dataset: GeneratedDataset) -> None:
    for o in dataset.orders:
        for item in o.items:
            assert item.cleared >= item.opened
