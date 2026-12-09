# Instructions for AI coding agents

You are working on **Clear-to-Close Copilot**, a mortgage closing-risk prediction PoC built for
the AAPNA Hackathon 2026. Read this file fully before changing anything.

## Non-negotiable rules

1. **Synthetic data only.** Never ask for, use or generate anything resembling real client or
   production data. See `DATA_POLICY.md`.
2. **Follow the architecture.** Read `docs/architecture.md` and `docs/adr/` first.
   Dependencies point inward: `api → application → domain`, `infrastructure → application`.
   `domain` imports only the standard library.
3. **ML scores, LLM explains** (ADR-0003). Never let an LLM compute or override a risk score.
4. **No secrets in code.** Read settings from `clear_to_close.infrastructure.config`.
5. **Small, reviewed steps.** One module per task. Do not implement features outside the
   current task.

## Before you write code

- Identify the layer(s) the change belongs to.
- Check for an existing port, error type, schema or helper before adding a new one.
- If the database schema changes, add an Alembic migration and update `docs/database-schema.md`.

## How to write code here

- Follow `docs/coding-standards.md` (Ruff, mypy strict, pytest; ESLint, Prettier, strict TS).
- Python: type hints everywhere, `from __future__ import annotations`, frozen dataclasses for
  value objects, `typing.Protocol` for ports, `logging.getLogger(__name__)` for logs.
- Raise `AppError` subclasses with a stable `code`; never return error dicts from use cases.
- Use cases: one class, one public `execute()` method, dependencies via constructor.
- Routers are thin: validate → call one use case → map to a response schema.
- Frontend: feature folders under `src/features/`, HTTP only via `src/shared/api/httpClient.ts`.

## After you write code

Run and make pass, from `backend/`:

```
ruff check . && ruff format --check . && mypy src && pytest
```

and from `frontend/`:

```
npm run lint && npm run typecheck && npm run build
```

Then summarise what changed, which files, and anything the reviewer should check.

## Commands

| Task | Command (from `backend/`) |
| --- | --- |
| Run API | `uvicorn clear_to_close.api.main:create_app --factory --reload --port 8000` |
| Apply migrations | `alembic upgrade head` |
| Generate synthetic data | `python -m clear_to_close.cli.generate_data --reset` |
| New migration | `alembic revision --autogenerate -m "description"` |
| Tests | `pytest` |
