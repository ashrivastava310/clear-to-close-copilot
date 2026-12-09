# ADR-0008: Design direction “Approach” with crimson brand palette

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

The PoC must look distinctive in a five-minute demo yet stay instantly understandable to
operations staff. Generic dashboards (KPI card grids) and chatbots are what most teams will show.

## Decision

- Organise the product around orders “on approach” to their closing day: a briefing headline,
  an approach radar and a triage list, an order dossier with a risk ledger and what-if switches,
  and a Ctrl/⌘K Copilot palette.
- Use a crimson / white / charcoal palette inspired by the account's colours, without its logo or
  name; crimson is reserved for brand chrome and never encodes data.
- Plus Jakarta Sans, Geist and Geist Mono, self-hosted. Only free, open-source libraries.
- Details in `docs/design-system.md`.

## Consequences

- One consistent visual language across all modules, defined by tokens.
- High risk and brand colour are both red; mitigated by always labelling risk with a number and a word.
