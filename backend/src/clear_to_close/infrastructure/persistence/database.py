"""Engine and session factory creation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker


def _ensure_sqlite_directory(database_url: str) -> None:
    url = make_url(database_url)
    if url.get_backend_name() == "sqlite" and url.database not in (None, "", ":memory:"):
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)


def _configure_sqlite(dbapi_connection: Any, _record: Any) -> None:
    """Enforce foreign keys and use WAL for better read concurrency (ADR-0004)."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def create_db_engine(database_url: str, *, echo: bool = False, autocommit: bool = False) -> Engine:
    """Create an engine with the right options for SQLite or SQL Server."""
    backend = make_url(database_url).get_backend_name()
    options: dict[str, Any] = {"echo": echo, "pool_pre_ping": True}
    if backend == "sqlite":
        _ensure_sqlite_directory(database_url)
        options["connect_args"] = {"check_same_thread": False}
    elif backend == "mssql":
        # Send bulk inserts in one round trip instead of row by row.
        options["fast_executemany"] = True
    if autocommit:
        options["isolation_level"] = "AUTOCOMMIT"
    engine = create_engine(database_url, **options)
    if backend == "sqlite":
        event.listen(engine, "connect", _configure_sqlite)
    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Session factory; sessions do not expire objects on commit, so DTOs stay readable."""
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
