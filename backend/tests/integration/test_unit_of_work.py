"""SqlAlchemyUnitOfWork transaction behaviour."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select

from clear_to_close.api.dependencies import Container
from clear_to_close.infrastructure.persistence.models import StateModel
from clear_to_close.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.integration


def _state_count(container: Container) -> int:
    with container.session_factory() as session:
        return session.scalar(select(func.count()).select_from(StateModel)) or 0


def test_unit_of_work_commit_persists(container: Container) -> None:
    with SqlAlchemyUnitOfWork(container.session_factory) as uow:
        uow.session.add(StateModel(code="CA", name="California"))
        uow.commit()
    assert _state_count(container) == 1


def test_unit_of_work_without_commit_rolls_back(container: Container) -> None:
    with SqlAlchemyUnitOfWork(container.session_factory) as uow:
        uow.session.add(StateModel(code="CA", name="California"))
    assert _state_count(container) == 0


def test_unit_of_work_exception_rolls_back(container: Container) -> None:
    def _fail() -> None:
        with SqlAlchemyUnitOfWork(container.session_factory) as uow:
            uow.session.add(StateModel(code="CA", name="California"))
            uow.session.flush()
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        _fail()
    assert _state_count(container) == 0


def test_unit_of_work_session_outside_block_raises(container: Container) -> None:
    uow = SqlAlchemyUnitOfWork(container.session_factory)
    with pytest.raises(RuntimeError, match="outside"):
        _ = uow.session
