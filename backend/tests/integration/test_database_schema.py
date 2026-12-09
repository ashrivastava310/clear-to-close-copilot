"""Migrations and database constraints."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from clear_to_close.domain.enums import LoanPurpose, LoanType, OrderStatus
from clear_to_close.infrastructure.persistence.base import Base
from clear_to_close.infrastructure.persistence.models import (
    CountyModel,
    OrderModel,
    ProcessorModel,
    StateModel,
)

pytestmark = pytest.mark.integration

NOW = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)


def _seed_reference(session: Session) -> tuple[int, int]:
    session.add(StateModel(code="TX", name="Texas"))
    county = CountyModel(state_code="TX", name="Travis", recording_backlog_days=3)
    processor = ProcessorModel(display_name="Alex Doe", team="Closing A")
    session.add_all([county, processor])
    session.flush()
    return county.id, processor.id


def _order(county_id: int, processor_id: int, **overrides: object) -> OrderModel:
    values: dict[str, object] = {
        "order_number": "CTC-000001",
        "county_id": county_id,
        "processor_id": processor_id,
        "loan_type": LoanType.FHA,
        "loan_purpose": LoanPurpose.PURCHASE,
        "loan_amount": Decimal("325000.00"),
        "opened_at": NOW,
        "scheduled_close_date": date(2026, 12, 20),
        "current_status": OrderStatus.CURATIVE,
    }
    values.update(overrides)
    return OrderModel(**values)


def test_migrations_create_every_model_table(engine: Engine) -> None:
    tables = set(inspect(engine).get_table_names())
    assert set(Base.metadata.tables) <= tables


def test_foreign_keys_are_enforced(engine: Engine) -> None:
    with Session(engine) as session:
        session.add(_order(county_id=999, processor_id=999))
        with pytest.raises(IntegrityError):
            session.flush()


def test_order_round_trip_keeps_utc_and_decimal(engine: Engine) -> None:
    with Session(engine) as session:
        county_id, processor_id = _seed_reference(session)
        session.add(_order(county_id, processor_id))
        session.commit()
    with Session(engine) as session:
        order = session.query(OrderModel).one()
        assert order.opened_at == NOW
        assert order.opened_at.tzinfo is not None
        assert order.loan_amount == Decimal("325000.00")
        assert order.is_synthetic is True


def test_non_synthetic_order_is_rejected(engine: Engine) -> None:
    with Session(engine) as session:
        county_id, processor_id = _seed_reference(session)
        session.add(_order(county_id, processor_id, is_synthetic=False))
        with pytest.raises(IntegrityError, match="synthetic_only"):
            session.flush()


def test_invalid_enum_value_is_rejected_by_database(engine: Engine) -> None:
    with Session(engine) as session:
        county_id, processor_id = _seed_reference(session)
        session.add(_order(county_id, processor_id))
        session.commit()
    with engine.begin() as connection, pytest.raises(IntegrityError):
        connection.execute(text("UPDATE orders SET loan_type = 'JUMBO'"))


def test_naive_datetime_is_rejected(engine: Engine) -> None:
    with Session(engine) as session:
        county_id, processor_id = _seed_reference(session)
        session.add(_order(county_id, processor_id, opened_at=datetime(2026, 12, 1)))  # noqa: DTZ001
        with pytest.raises(StatementError, match="Naive datetimes"):
            session.flush()


def test_negative_loan_amount_is_rejected(engine: Engine) -> None:
    with Session(engine) as session:
        county_id, processor_id = _seed_reference(session)
        session.add(_order(county_id, processor_id, loan_amount=Decimal("-1")))
        with pytest.raises(IntegrityError, match="loan_amount_positive"):
            session.flush()
