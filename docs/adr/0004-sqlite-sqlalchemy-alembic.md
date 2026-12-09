# ADR-0004: SQLite with SQLAlchemy 2.0 and Alembic

- **Status:** Accepted; database choice superseded by ADR-0009
- **Date:** 2026-12-09

## Context

The PoC runs on a single laptop and must start without installing a database server. A
production deployment would use a server database.

## Decision

- Use SQLite for the PoC, accessed only through SQLAlchemy 2.0 ORM.
- Manage every schema change with Alembic migrations; never create tables ad hoc.
- Enable `PRAGMA foreign_keys=ON` and WAL journal mode on every connection.
- Keep the schema portable: no SQLite-only types; enums stored as constrained strings;
  money as `Numeric(12, 2)`; timestamps stored in UTC.

## Consequences

- Zero-setup local development and demo.
- Moving to PostgreSQL is a connection-string change plus a migration run.
- SQLite allows one writer at a time; acceptable for a single-user PoC.
