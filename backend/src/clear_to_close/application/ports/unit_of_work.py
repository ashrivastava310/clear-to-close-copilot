"""Unit of Work port: one transaction boundary per use case."""

from __future__ import annotations

from types import TracebackType
from typing import Protocol, Self


class UnitOfWork(Protocol):
    """Groups repository operations into one atomic transaction.

    Usage in a use case::

        with self._uow as uow:
            ...  # use uow.<repository>
            uow.commit()

    Leaving the block without ``commit()`` rolls back. Repositories are added to concrete
    implementations as features need them (for example ``orders``, ``predictions``).
    """

    def __enter__(self) -> Self:
        """Start the transaction."""
        ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """End the transaction, rolling back anything not committed."""
        ...

    def commit(self) -> None:
        """Persist all changes made in this unit of work."""
        ...

    def rollback(self) -> None:
        """Discard all changes made in this unit of work."""
        ...
