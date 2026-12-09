"""Alembic environment: uses the application's settings and ORM metadata."""

from __future__ import annotations

from logging.config import fileConfig

from typing import Any

from alembic import context
from alembic.autogenerate.api import AutogenContext
from sqlalchemy import Connection

from clear_to_close.infrastructure.persistence import models  # noqa: F401  (registers tables)
from clear_to_close.infrastructure.persistence.base import Base
from clear_to_close.infrastructure.persistence.database import create_db_engine
from clear_to_close.infrastructure.persistence.types import UtcDateTime

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    # A URL passed programmatically (tests) wins over application settings.
    url = config.get_main_option("sqlalchemy.url")
    if url:
        return url
    from clear_to_close.infrastructure.config import Settings  # noqa: PLC0415

    return Settings().sqlalchemy_url  # type: ignore[call-arg]


def _render_item(type_: str, obj: Any, autogen_context: AutogenContext) -> str | bool:
    """Render project-specific column types with a proper import in generated migrations."""
    if type_ == "type" and isinstance(obj, UtcDateTime):
        autogen_context.imports.add(
            "from clear_to_close.infrastructure.persistence.types import UtcDateTime"
        )
        return "UtcDateTime()"
    return False


def _configure(connection: Connection | None = None, url: str | None = None) -> None:
    context.configure(
        connection=connection,
        url=url,
        target_metadata=target_metadata,
        render_as_batch=True,  # SQLite needs batch mode to alter tables
        compare_type=True,
        render_item=_render_item,
        literal_binds=connection is None,
    )


def run_migrations_offline() -> None:
    """Emit SQL to stdout without a database connection."""
    _configure(url=_database_url())
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Apply migrations to the configured database."""
    engine = create_db_engine(_database_url())
    with engine.connect() as connection:
        _configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
