# ADR-0002: Clean Architecture for the backend

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

The PoC must be demo-ready in a week but is meant to grow into a client-ready product. Business
rules (risk tiers, delay causes, title logic) must stay stable while technologies change:
SQLite may become PostgreSQL, the LLM vendor may change, the model may be retrained.

## Decision

Organise the backend into four layers — `domain`, `application`, `infrastructure`, `api` —
with dependencies pointing inward only. External services are reached through ports
(`typing.Protocol`) defined in `application/ports/` and implemented in `infrastructure/`.
Dependencies are wired in a single composition root, `api/dependencies.py`.

An automated test checks imports so the rule cannot erode silently.

## Consequences

- More files than a single-module script; each new feature touches up to five places.
- Use cases and domain logic are unit-testable without a database, network or model file.
- Replacing an adapter (database, LLM vendor, model) does not touch business logic.
