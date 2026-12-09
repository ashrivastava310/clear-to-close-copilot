# Coding standards

These rules apply to everyone, human or AI agent. Tools enforce most of them automatically;
code that fails lint, type checks or tests is not merged.

## 1. General principles

- **Readable first.** Code is read far more often than written. Prefer clear over clever.
- **Small units.** Functions do one thing; aim for under 30 lines. Modules hold one concept.
- **Explicit over implicit.** Type hints everywhere, no hidden globals, no magic strings —
  use enums and constants.
- **Fail loudly at the edge, never silently in the middle.** Validate input at the API
  boundary; raise typed errors; never swallow exceptions.
- **No dead code.** Delete it; Git remembers.

## 2. SOLID in this codebase

| Principle | What it means here | Example |
| --- | --- | --- |
| Single responsibility | A class has one reason to change | `ScoreOrder` scores; it does not format HTTP responses |
| Open/closed | Extend with new classes, not edits to stable ones | A new LLM vendor is a new `LlmClient` adapter |
| Liskov substitution | Any adapter can replace another of the same port | `FakeRiskModel` in tests behaves like `LightGbmRiskModel` |
| Interface segregation | Small, focused ports | `OrderRepository` and `PredictionRepository`, not one `Repository` |
| Dependency inversion | Use cases depend on ports, not concrete classes | Constructor injection, wired in `api/dependencies.py` |

## 3. Python (backend)

### Tooling

| Tool | Purpose | Command |
| --- | --- | --- |
| Ruff | Lint and format (replaces flake8, isort, black) | `ruff check .` · `ruff format .` |
| mypy | Static types, strict mode | `mypy src` |
| pytest | Tests with coverage | `pytest` |
| pre-commit | Runs the above before each commit | `pre-commit install` once |

### Conventions

- Python 3.11+, PEP 8 via Ruff, line length 100.
- `snake_case` functions and variables, `PascalCase` classes, `UPPER_SNAKE` constants,
  `_leading_underscore` for module-private names.
- Every public function, method and class has type hints and a one-line docstring saying
  *what* it does; comments explain *why*, not what.
- Use `from __future__ import annotations` in every module.
- Immutable data by default: `@dataclass(frozen=True, slots=True)` for value objects and DTOs.
- Ports are `typing.Protocol`s; no inheritance needed in adapters.
- Never use `print`; get a logger with `logging.getLogger(__name__)`.
- Never catch bare `Exception` except in the centralized handlers and at process boundaries.
- Datetimes are timezone-aware UTC; obtain "now" from the `Clock` port in application code.
- Money is `Decimal`, never `float`.
- SQL only through SQLAlchemy; never build SQL strings from input.

### Layer rules

See [architecture.md](architecture.md#2-layers-and-the-dependency-rule). The import rule is
enforced by `tests/unit/test_architecture.py`.

### Errors

- Raise a subclass of `AppError` (`domain/errors.py`, `application/errors.py`).
- Each error has a stable machine-readable `code` (e.g. `ORDER_NOT_FOUND`) and a safe,
  human-readable message. Never put secrets or personal data in messages.
- Routers do not catch errors; `api/errors.py` maps them to HTTP responses.

### Logging

- Use structured fields: `logger.info("Order scored", extra={"order_id": 42, "tier": "HIGH"})`.
- Levels: `DEBUG` diagnostic detail · `INFO` business events · `WARNING` recoverable problems ·
  `ERROR` failed operations · `CRITICAL` the service cannot continue.
- Never log secrets, API keys, full documents or LLM prompts containing document text.

### Tests

- Layout mirrors `src/`: `tests/unit/...` for domain and application, `tests/integration/...`
  for adapters and API.
- Name tests `test_<unit>_<behaviour>_<expected>`.
- Arrange–Act–Assert; one behaviour per test.
- Unit tests use fakes for ports, never the real database or network.
- Target ≥ 80% line coverage on `domain` and `application`.

## 4. TypeScript and React (frontend)

| Tool | Purpose | Command |
| --- | --- | --- |
| ESLint | Lint (typescript-eslint, react-hooks) | `npm run lint` |
| Prettier | Format | `npm run format` |
| tsc | Type check, `strict: true` | `npm run typecheck` |

- Function components and hooks only; no class components except the error boundary.
- `PascalCase` component files (`RiskBadge.tsx`), `camelCase` hooks prefixed `use`
  (`useRiskQueue.ts`), `kebab-case` feature folders (`risk-queue/`).
- No `any`; use `unknown` and narrow.
- All HTTP through `src/shared/api/httpClient.ts`; components never call `fetch` directly.
- Server state in TanStack Query; local UI state in `useState`; no global store until needed.
- A feature imports from `shared/` only, never from another feature.
- Accessible by default: labels for inputs, `alt` text, keyboard-reachable controls.

## 5. Git

See [development-workflow.md](development-workflow.md) for branching, commit messages and
reviews.
