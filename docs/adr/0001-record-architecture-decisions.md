# ADR-0001: Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

The team is small, works after hours, and uses AI coding agents heavily. Decisions made in chat
are easily lost, and an agent cannot follow a rule it has never seen.

## Decision

Record every significant decision as a short Architecture Decision Record (ADR) in
`docs/adr/`, numbered sequentially, using this template: Context, Decision, Consequences.
An ADR is never edited after acceptance; a later ADR supersedes it.

## Consequences

- New team members and AI agents can learn *why* the code looks the way it does.
- Changing a recorded decision requires a new ADR, which forces a conscious choice.
