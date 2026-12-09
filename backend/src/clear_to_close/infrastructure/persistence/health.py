"""Database health probe."""

from __future__ import annotations

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from clear_to_close.application.errors import ExternalServiceError


class DatabaseHealthProbe:
    """Checks that the database accepts a trivial query."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @property
    def name(self) -> str:
        """Dependency name shown in readiness reports."""
        return "database"

    def check(self) -> None:
        """Run ``SELECT 1``; raise ExternalServiceError if it fails."""
        try:
            with self._engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError as error:
            raise ExternalServiceError(
                "Database is unavailable.", code="DATABASE_UNAVAILABLE"
            ) from error
