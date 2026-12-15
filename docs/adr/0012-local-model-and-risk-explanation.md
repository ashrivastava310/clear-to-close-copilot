# ADR-0012: Local open-weights model and the plain-English risk explanation

- **Status:** Accepted
- **Date:** 2026-12-10

## Context

We want AI to work inside the existing product, not as a separate assistant, and sensitive data
must never leave the machine. Research (see the "Mortgage-domain AI" research doc) found that
training or fine-tuning a model is not needed at this stage: a general open-weights model,
given the facts and short approved reference notes, covers our needs. Everything that works
today must keep working exactly as it is.

## Decision

- **New provider `CTC_LLM_PROVIDER=local`.** `LocalJsonLlm` calls an Ollama server on this
  machine (`CTC_LLM_LOCAL_URL`, default `http://127.0.0.1:11434`, `/api/chat`, `format: json`).
  Loopback addresses only, enforced in settings and in the adapter; no proxy, no key. Default
  model `qwen3:8b` (Apache 2.0), overridable with `CTC_LLM_MODEL`. It implements the existing
  `JsonLlm` port, so the title reader, drafts and Ask the Copilot can use it with the offline
  engine as automatic fallback (ADR-0010). The engine shows as "Local model · <name>".
- **New capability: risk explanation.** `GET /api/v1/orders/{n}/risk-explanation` returns a
  two-to-three sentence summary, one next step and the reference notes used. Port
  `RiskExplainer`; engines offline (templates), LLM and fallback. The use case passes the model's
  own probability, base rate, cause, top drivers and recommendations; ADR-0003 stands: the
  explanation never changes or recomputes the score. A reply quoting a percentage that is not
  in the facts or notes is rejected and the offline engine answers. Results are cached per order
  and scoring run (fallback answers are not cached, so the model is tried again).
- **Reference notes instead of a vector store.** `infrastructure/knowledge/reference_notes.md`
  holds short notes written by the team from public sources (CFPB TRID rule, ALTA commitment,
  Regulation Z payoff rule, agency guide topics). `KeywordReferenceLibrary` picks notes by topic
  (the drivers' resolution keys, Closing Disclosure timing when closing is within five days,
  and the likely cause). No embeddings or vector database while the set is this small.
- **Off by default.** `CTC_RISK_EXPLANATION_ENABLED=false` → the endpoint answers 404
  `FEATURE_DISABLED` and the order page shows nothing new. `CTC_LLM_PROVIDER` stays `offline`.
- No change to existing endpoints, schemas, scoring or UI behaviour.

## Update, 14 Dec: slow models must never stall the app

Found in testing on a laptop CPU, where an 8B model can need a minute per answer:

- `LocalJsonLlm` streams the reply and enforces `CTC_LLM_TIMEOUT_SECONDS` as a limit on the
  **whole** answer. At the limit it closes the connection, which also makes Ollama drop the job,
  so abandoned answers never queue up in front of the next request. The offline engine answers.
- The commitment upload runs its reading off the event loop, so the rest of the app keeps
  answering while the model reads.
- Email drafts accept `quick: true` for the instant template; the draft dialog offers it after a
  few seconds. Every AI screen shows the seconds waited, and the browser gives up after 90 s.
- Idle animations were removed and cards no longer use backdrop blur, to keep pages light.

## Consequences

- With both settings at their defaults the product behaves exactly as before.
- The explanation works without any model (offline engine); Ollama only improves the wording.
- On a CPU-only laptop the local model can take tens of seconds; raise
  `CTC_LLM_TIMEOUT_SECONDS` (max 120) and open the demo orders once beforehand to fill the cache.
- Fine-tuning (LoRA) stays out of scope until an evaluation set shows a gap prompts cannot fix.
