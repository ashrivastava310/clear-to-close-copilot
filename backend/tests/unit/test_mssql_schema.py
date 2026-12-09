"""The schema compiles to valid SQL Server DDL (checked offline, no server needed)."""

from __future__ import annotations

from sqlalchemy.dialects import mssql
from sqlalchemy.schema import CreateTable

from clear_to_close.infrastructure.persistence import models  # noqa: F401  (registers tables)
from clear_to_close.infrastructure.persistence.base import Base


def _ddl() -> str:
    dialect = mssql.dialect()
    return "\n".join(
        str(CreateTable(t).compile(dialect=dialect)) for t in Base.metadata.sorted_tables
    )


def test_mssql_ddl_avoids_unsupported_syntax() -> None:
    ddl = _ddl()
    for unsupported in ("RESTRICT", "IS TRUE", "length("):
        assert unsupported not in ddl


def test_mssql_ddl_uses_utc_defaults_and_datetime2() -> None:
    ddl = _ddl()
    assert "SYSUTCDATETIME()" in ddl
    assert "DATETIME2" in ddl
    assert "LEN(" in ddl


def test_no_table_has_two_cascade_paths_from_orders() -> None:
    title_items = Base.metadata.tables["title_items"]
    actions = {fk.column.table.name: fk.ondelete for fk in title_items.foreign_keys}
    assert actions == {"orders": "CASCADE", "document_uploads": "NO ACTION"}


def test_active_model_query_is_valid_tsql() -> None:
    """SQL Server has no `IS 1`; booleans must compare with `= 1` (regression test)."""
    from sqlalchemy import select, true  # noqa: PLC0415

    from clear_to_close.infrastructure.persistence.models import ModelVersionModel  # noqa: PLC0415

    query = select(ModelVersionModel.id).where(ModelVersionModel.is_active == true())
    sql = str(query.compile(dialect=mssql.dialect()))
    assert "IS 1" not in sql
    assert "= 1" in sql


def test_source_never_compares_booleans_with_is_true() -> None:
    from pathlib import Path  # noqa: PLC0415

    src = Path(__file__).resolve().parents[2] / "src"
    offenders = [p.name for p in src.rglob("*.py") if ".is_(True)" in p.read_text(encoding="utf-8")]
    assert offenders == []
