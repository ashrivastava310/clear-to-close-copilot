# ADR-0006: API-key authentication for the PoC

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

The PoC runs locally and is demonstrated by the team. A production system would integrate with
the client's identity provider (SSO / OAuth 2.0).

## Decision

- Protect all `/api/v1` business endpoints with an `X-API-Key` header, compared in constant
  time against a key loaded from the environment.
- Health endpoints stay public.
- Authentication is a single FastAPI dependency (`require_api_key`), so it can be replaced with
  an OAuth 2.0 / JWT dependency without changing routers.

## Consequences

- Simple to run in the demo; no user database is needed.
- No per-user permissions in the PoC; the audit log records the actor as "api-key".
