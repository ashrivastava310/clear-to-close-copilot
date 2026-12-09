"""SQLAlchemy implementation of the UnitOfWork port."""

from __future__ import annotations

from types import TracebackType
from typing import Self

from sqlalchemy.orm import Session, sessionmaker


class SqlAlchemyUnitOfWork:
    """One session and transaction per ``with`` block.

    Repositories for each feature are attached in ``__enter__`` as modules are added, for
    example ``self.orders = SqlAlchemyOrderRepository(self.session)``.
    """

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None

    @property
    def session(self) -> Session:
        """The active session. Only valid inside the ``with`` block."""
        if self._session is None:
            raise RuntimeError("UnitOfWork used outside a 'with' block.")
        return self._session

    def __enter__(self) -> Self:
        """Open a session."""
        self._session = self._session_factory()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Roll back anything not committed and close the session."""
        try:
            self.rollback()
        finally:
            self.session.close()
            self._session = None

    def commit(self) -> None:
        """Commit the transaction."""
        self.session.commit()

    def rollback(self) -> None:
        """Roll back the transaction."""
        self.session.rollback()
