"""The generator writes a valid dataset that satisfies every database constraint."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from clear_to_close.api.dependencies import Container
from clear_to_close.cli.generate_data import reset_data, summarise, write_dataset
from clear_to_close.infrastructure.persistence.models import OrderModel, StateModel
from clear_to_close.infrastructure.synthetic.generator import (
    GeneratorConfig,
    SyntheticDataGenerator,
)

pytestmark = pytest.mark.integration

SMALL = GeneratorConfig(
    seed=3, historical_orders=120, open_orders=10, as_of=datetime(2026, 12, 11, 8, 0, tzinfo=UTC)
)


def _count(session: Session, model: type) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def test_dataset_is_written_and_reset_is_repeatable(container: Container) -> None:
    for _ in range(2):  # second pass proves --reset works on a populated database
        dataset = SyntheticDataGenerator(SMALL).generate()
        with Session(container.engine) as session, session.begin():
            reset_data(session)
            write_dataset(session, dataset)
    with Session(container.engine) as session:
        assert _count(session, OrderModel) == 130
        assert _count(session, StateModel) > 0
        open_orders = session.scalars(
            select(OrderModel).where(OrderModel.actual_close_date.is_(None))
        ).all()
        assert len(open_orders) == 10


def test_summary_reports_rate_and_causes() -> None:
    summary = summarise(SyntheticDataGenerator(SMALL).generate())
    assert summary["historical_orders"] == 120
    assert summary["open_orders"] == 10
    assert 0.0 <= float(summary["delay_rate"]) <= 1.0  # type: ignore[arg-type]
