# Architecture

Clear-to-Close Copilot follows **Clean Architecture**: business rules sit at the centre and
know nothing about frameworks, databases or AI vendors. Everything technical is an adapter that
plugs into an interface (a *port*) defined by the inner layers.

## 1. Goals that shape the design

| Goal | How the architecture supports it |
| --- | --- |
| Add features without rewriting | New use cases are new classes in `application/`; new adapters implement existing ports |
| Swap technology | SQLite → PostgreSQL, OpenAI → Claude, LightGBM → another model: change one adapter |
| Testability | Domain and application layers run in unit tests with fakes, no database or network |
| Auditability | ML produces the score deterministically; the LLM never sets a score (ADR-0003) |
| Safety | Validation at the API edge, centralized errors, redacted logs, synthetic data only |

## 2. Layers and the dependency rule

```mermaid
flowchart TB
    api["api/ — FastAPI routers, schemas, middleware, error handlers"]
    infra["infrastructure/ — SQLAlchemy, Alembic, ML adapters, LLM adapters, logging, config"]
    app["application/ — use cases, DTOs, ports (interfaces)"]
    domain["domain/ — entities, value objects, enums, domain errors"]
    api --> app
    infra --> app
    app --> domain
    api -. main.py + dependencies.py only .-> infra
```

**Rule: source-code dependencies point inward only.**

| Layer | May import | Must never import |
| --- | --- | --- |
| `domain` | Python standard library | `application`, `infrastructure`, `api`, FastAPI, SQLAlchemy, pydantic, ML/LLM libraries |
| `application` | `domain` | `infrastructure`, `api`, FastAPI, SQLAlchemy |
| `infrastructure` | `application`, `domain`, third-party libraries | `api` |
| `api` | `application`, `domain`; `infrastructure` **only** in `api/main.py` and `api/dependencies.py` (the composition root) | — |

This rule is enforced by an automated test (`tests/unit/test_architecture.py`), so a violation
fails the build.

### What lives where

| Folder | Responsibility | Examples |
| --- | --- | --- |
| `domain/` | Business vocabulary and invariants | `RiskTier.from_probability()`, `DelayCause`, `LoanType`, `DomainError` |
| `application/ports/` | Interfaces the core needs from the outside world | `UnitOfWork`, `OrderRepository`, `RiskModel`, `LlmClient`, `Clock` |
| `application/use_cases/` | One class per business operation | `ScoreOrder`, `UploadTitleCommitment`, `AskCopilot` (added per module) |
| `infrastructure/config/` | Typed settings from environment / `.env` | `Settings` |
| `infrastructure/logging/` | Structured JSON logging, request correlation, secret redaction | `configure_logging()` |
| `infrastructure/persistence/` | ORM models, session, repositories, Unit of Work | `SqlAlchemyUnitOfWork` |
| `infrastructure/ml/` | Model loading, inference, SHAP (phase 2) | `LightGbmRiskModel` |
| `infrastructure/llm/` | LLM vendor adapters, prompt templates (phase 5) | `AzureOpenAiClient` |
| `api/` | HTTP boundary: routing, request/response schemas, auth, errors | `routers/health.py` |
| `cli/` | Command-line entry points; like `api/main.py`, a composition root | `generate_data.py` |

## 3. Runtime components

```mermaid
flowchart LR
    gen["Synthetic data generator (CLI)"] --> db[(SQLite)]
    train["Training pipeline (CLI)"] --> artifacts[[Model artifacts + metadata]]
    db --> train
    subgraph backend["FastAPI backend"]
        routers["Routers /api/v1"] --> usecases["Use cases"]
        usecases --> repos["Repositories (UoW)"]
        usecases --> model["RiskModel adapter"]
        usecases --> llm["LLM adapter"]
    end
    repos --> db
    model --> artifacts
    llm --> vendor(("LLM API"))
    web["React web app"] --> routers
    oms["Order system (future)"] --> routers
```

- **Offline:** the generator writes synthetic data; the training pipeline reads it and writes
  versioned model artifacts plus a `model_versions` row.
- **Online:** the API loads the active model version at start-up and serves scoring,
  explanations, uploads and Copilot questions.

## 4. Request lifecycle

1. `RequestContextMiddleware` assigns or accepts an `X-Request-ID`, stores it in a context
   variable and logs method, path, status and duration when the request ends.
2. `SecurityHeadersMiddleware` adds standard security headers to every response.
3. The router validates input with pydantic schemas (`api/schemas/`).
4. Protected routes require `X-API-Key` (dependency `require_api_key`).
5. The router calls **one** use case. Use cases receive their ports through constructor
   injection, wired in `api/dependencies.py`.
6. The use case works through the Unit of Work; it commits once on success.
7. Errors are raised as `AppError` subclasses and converted to RFC 7807
   `application/problem+json` responses by the centralized handlers in
   `api/errors.py`. Unexpected exceptions become a generic 500 with the request ID; stack
   traces are logged, never returned.

## 5. Cross-cutting concerns

| Concern | Implementation | Location |
| --- | --- | --- |
| Configuration | `pydantic-settings`, `CTC_` env prefix, secrets as `SecretStr`, validated at start-up | `infrastructure/config/settings.py` |
| Logging | stdlib `logging`, JSON formatter, request ID on every line, secret redaction filter | `infrastructure/logging/` |
| Error handling | `AppError` hierarchy → problem+json; one place for mapping | `domain/errors.py`, `application/errors.py`, `api/errors.py` |
| Authentication | API key header for the PoC, constant-time comparison; pluggable for SSO later (ADR-0006) | `api/security.py` |
| Database | SQLAlchemy 2.0, Alembic migrations, SQLite with foreign keys and WAL (ADR-0004) | `infrastructure/persistence/` |
| Time | `Clock` port so tests control "now" | `application/ports/clock.py` |

## 6. How to add a feature (the standard path)

1. **Domain** — add or extend entities, value objects and rules. Unit-test them.
2. **Ports** — if the feature needs something external, define a `Protocol` in
   `application/ports/`.
3. **Use case** — add a class in `application/use_cases/` with a single `execute()` method.
   Unit-test it with fake ports.
4. **Adapter** — implement the port in `infrastructure/`. Integration-test it.
5. **API** — add request/response schemas and a thin router that calls the use case.
6. **Wire** — register the dependencies in `api/dependencies.py`.
7. **Migrate** — if the schema changes, `alembic revision --autogenerate -m "..."`, review
   the script, commit it.
8. **Document** — update `docs/` and add an ADR if a significant decision was made.

## 7. Planned modules

| Phase | Module | Main additions |
| --- | --- | --- |
| 1 | Synthetic data generator (done) | `cli/generate_data.py`, `infrastructure/synthetic/` |
| 2 | Features and models | `domain/features.py`, `infrastructure/ml/`, `tools/train_models.py` |
| 3 | Scoring and orders API | `ScoreOrder`, `GetOrderRisk`, `ListRiskQueue` use cases; `/api/v1/orders` |
| 4 | Web app | `frontend/src/features/risk-queue`, `features/order-detail` |
| 5 | LLM services | `LlmClient` adapter, `ExtractTitleCommitment`, `DraftAction`, `AskCopilot` |
| 6 | Analytics and demo hardening | `/api/v1/analytics`, response cache, demo seed |

## 8. Decisions

Significant decisions are recorded as ADRs in [docs/adr/](adr/). Read them before changing
anything they cover.
