"""Create the project's own SQL Server database if it does not exist yet.

Safety rules (ADR-0009):
- Connects to `master` only to run CREATE DATABASE for our configured name.
- Never drops, alters or reads any other database.
- The name is validated by Settings (letters, digits, underscore) before it reaches SQL.

Usage (from backend/, venv active):
    python -m clear_to_close.cli.create_database
"""

from __future__ import annotations

import logging

from sqlalchemy import text

from clear_to_close.infrastructure.config import DatabaseBackend, Settings
from clear_to_close.infrastructure.logging import configure_logging
from clear_to_close.infrastructure.persistence.database import create_db_engine

logger = logging.getLogger("clear_to_close.cli.create_database")


def ensure_database(settings: Settings) -> bool:
    """Create the configured SQL Server database. Returns True if it was created now."""
    name = settings.sqlserver_database  # validated: ^[A-Za-z][A-Za-z0-9_]{0,63}$
    engine = create_db_engine(settings.sqlserver_master_url, autocommit=True)
    try:
        with engine.connect() as connection:
            exists = connection.execute(text("SELECT DB_ID(:name)"), {"name": name}).scalar()
            if exists is not None:
                return False
            # Identifiers cannot be bound parameters; the name is validated and bracket-quoted.
            connection.execute(text(f"CREATE DATABASE [{name}]"))
            return True
    finally:
        engine.dispose()


def main() -> int:
    """Entry point."""
    settings = Settings()
    configure_logging(settings)
    if settings.database_url or settings.database_backend is not DatabaseBackend.SQLSERVER:
        logger.info("Not using SQL Server; nothing to create")
        return 0
    created = ensure_database(settings)
    logger.info(
        "Database created" if created else "Database already exists; left unchanged",
        extra={"database": settings.sqlserver_database, "server": settings.sqlserver_host},
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        logging.getLogger(__name__).exception("Command failed")
        raise SystemExit(1) from None
