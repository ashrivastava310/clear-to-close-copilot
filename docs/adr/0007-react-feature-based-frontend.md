# ADR-0007: Feature-based React frontend

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

The web app will grow from two screens to several, built by different people and AI agents.
Grouping code by type (all components in one folder, all hooks in another) scatters each
feature across the tree.

## Decision

- React 18 + TypeScript (strict) + Vite.
- Code is grouped by feature under `src/features/<feature>/` (components, hooks, API calls,
  types for that feature). Shared, feature-agnostic code lives in `src/shared/`.
- Server state uses TanStack Query; all HTTP goes through one typed client in
  `src/shared/api/` that attaches the API key, the request ID and maps problem+json errors.
- A feature may import from `shared/`, never from another feature.

## Consequences

- Each feature can be added, reviewed or removed as one folder.
- One place handles HTTP errors, auth headers and retries.
