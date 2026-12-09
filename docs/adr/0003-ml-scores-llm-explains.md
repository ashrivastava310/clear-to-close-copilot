# ADR-0003: ML produces the score; the LLM never does

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

Mortgage operations is a regulated environment. Risk scores must be repeatable and explainable.
LLM output varies between calls and can be wrong with confidence.

## Decision

- Delay probability, risk tier and delay cause come **only** from trained ML models, with
  per-order SHAP contributions as the explanation source.
- The LLM is used for: extracting structured data from documents, rephrasing model factors in
  plain English, drafting actions, and answering questions **through tool calls** to our own
  use cases.
- LLM output that changes data (document extraction) is validated against a schema before
  it is stored, and is recorded with its source.

## Consequences

- Scores are deterministic for the same inputs and model version.
- The LLM can be unavailable without breaking scoring; the demo degrades gracefully.
- Explanations cannot cite factors the model did not produce.
