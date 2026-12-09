# ADR-0005: Synthetic data only

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

Hackathon rules prohibit real client or production data. The project lead works on the
Mortgage Connect account and has access to production systems.

## Decision

- All data is produced by the project's own generator, from fictional names and addresses.
- Every order row carries `is_synthetic = TRUE`, enforced by a database CHECK constraint.
- Generated documents are watermarked "SYNTHETIC — NOT A REAL DOCUMENT".
- No production data, logs, screenshots, schemas or code may be copied into the repository or
  into AI tools. See `DATA_POLICY.md`.

## Consequences

- Model accuracy figures say nothing about real-world performance and must never be presented
  as such.
- The schema is designed from public domain knowledge, not from any client system.
