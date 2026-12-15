"""A database that was never set up answers 503 with the setup steps, not a vague 500."""

import asyncio
import json

from clear_to_close.api.errors import handle_unexpected, is_missing_table


class OperationalError(Exception):  # stands in for sqlalchemy.exc.OperationalError
    pass


class ProgrammingError(Exception):  # stands in for sqlalchemy.exc.ProgrammingError
    pass


def _wrapped(inner: Exception) -> Exception:
    try:
        try:
            raise inner
        except Exception as cause:
            raise RuntimeError("query failed") from cause
    except RuntimeError as outer:
        return outer


def test_recognises_sqlite_and_sql_server_wording_anywhere_in_the_chain() -> None:
    assert is_missing_table(OperationalError("(sqlite3.OperationalError) no such table: orders"))
    assert is_missing_table(_wrapped(ProgrammingError("Invalid object name 'dbo.orders'. (208)")))


def test_other_database_errors_stay_internal_errors() -> None:
    assert not is_missing_table(OperationalError("database is locked"))
    assert not is_missing_table(ValueError("no such table"))


def test_missing_tables_answer_503_with_setup_steps() -> None:
    response = asyncio.run(handle_unexpected(None, OperationalError("no such table: orders")))  # type: ignore[arg-type]
    body = json.loads(response.body)
    assert response.status_code == 503
    assert body["code"] == "DATABASE_NOT_READY"
    assert "alembic upgrade head" in body["detail"]
