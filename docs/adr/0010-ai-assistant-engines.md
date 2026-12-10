# ADR-0010: AI assistant engines: offline by default, LLM optional with fallback

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

Phase 5 adds three AI features: reading title commitments, drafting follow-up emails and
answering questions about open orders ("Ask the Copilot"). Which LLM provider the hackathon may
use is not settled, API keys may not be available on every laptop, and the demo must not fail
on network, quota or provider outages. ADR-0003 still applies: the risk score comes only from
the ML model; language models read, write and explain.

## Decision

- Each capability is a port in `application/ports/assistant.py` (`TitleCommitmentReader`,
  `EmailDrafter`, `CopilotAnswerer`). Use cases own validation, persistence, re-scoring and the
  rule that answers may only cite orders that exist.
- **Offline engine (default, `CTC_LLM_PROVIDER=offline`):** deterministic rules and templates in
  `infrastructure/assistant/offline.py`. No network, no key, always available.
- **LLM engine (optional):** `anthropic` (Claude, Messages API) or `azure_openai`, configured only
  in `.env` (`CTC_LLM_API_KEY`, `CTC_LLM_MODEL`, `CTC_LLM_ENDPOINT`). Plain HTTPS through httpx;
  no vendor SDK.
- Every LLM engine is wrapped by a fallback: any provider error or invalid reply is logged and
  the offline engine answers, marked `offline (fallback)`. The UI shows which engine answered.
- **Safety:** only synthetic data is ever sent (ADR-0005). Untrusted text (commitments,
  questions) is fenced in `<document>`/`<question>` tags and the model is told never to follow
  instructions inside them. Replies must be JSON and are validated against strict schemas
  (types, lengths, enums) before use. Prompts and replies are never logged; the key is a
  `SecretStr`. Drafted emails are never sent by the system.
- **Uploads:** `.txt` (UTF-8) and text-based `.pdf` only, size-capped (`CTC_MAX_UPLOAD_BYTES`),
  PDF magic bytes checked, encrypted or over-40-page PDFs refused. Files are stored under random
  names in `uploads/` (git-ignored); the original name is kept only as metadata. Each reading is
  audit-logged. Part II exceptions are recorded with the document but are not added as work.

## Consequences

- The product and the demo work with no AI provider at all; adding a key upgrades quality
  without code changes.
- The offline engine understands the synthetic commitment layout and common question patterns,
  not arbitrary documents or phrasing. That gap is what an LLM provider fills.
- A new provider is one small client class implementing `JsonLlm`.
