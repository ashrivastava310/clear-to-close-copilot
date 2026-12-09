# ADR-0009: SQL Server LocalDB as the development database

- **Status:** Accepted (supersedes the database choice in ADR-0004; its other rules still apply)
- **Date:** 2026-12-09

## Context

The team inspects data with SQL Server Management Studio, as on the client account, and every
developer laptop already has SQL Server Express LocalDB. A file-based SQLite database cannot be
browsed in SSMS.

## Decision

- Development and demo use SQL Server LocalDB `(localdb)\MSSQLLocalDB`, database
  `ClearToCloseCopilot`, created by the project and used by nothing else.
- Authentication is **Windows integrated only**: no database user or password exists or is stored.
- Connection settings live only in `.env` (`CTC_DATABASE_BACKEND`, `CTC_SQLSERVER_*`), never in code.
  `TrustServerCertificate=yes` is accepted because LocalDB is local-only with a self-signed
  certificate; a shared server must use a trusted certificate.
- Python connects through SQLAlchemy + pyodbc + Microsoft ODBC Driver 17/18.
- `python -m clear_to_close.cli.create_database` creates the database if missing. It never drops or
  alters any database. Alembic creates and evolves the schema.
- The schema stays portable: `NO ACTION` instead of `RESTRICT`, at most one cascade path per table,
  `DATETIME2` UTC timestamps with `SYSUTCDATETIME()` defaults, length checks via `LEN`/`length`.
  Automated tests keep running on throwaway SQLite files; `tests/unit/test_mssql_schema.py`
  compiles the schema for SQL Server on every run.
- The migration history was re-baselined to a single portable `0001` before first release.

## Consequences

- The whole database (tables, keys, indexes, constraints, data) is browsable in SSMS.
- New developers need LocalDB and the ODBC driver; `scripts/setup-sqlserver.cmd` checks both.
- Switching back to SQLite is a `.env` change (`.env.sqlite.bak`).
