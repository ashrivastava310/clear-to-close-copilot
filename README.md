# Clear-to-Close Copilot

AI-powered closing risk prediction for mortgage operations. The system predicts which open
orders are likely to miss their scheduled closing date, explains why, and recommends the next
action for the processor.

> **Synthetic data only.** This repository never contains real client, production or
> Mortgage Connect data. See [DATA_POLICY.md](DATA_POLICY.md).

AAPNA Hackathon 2026 · Track 6 — Mortgage: AI Closing Risk Predictor.

---

## Repository layout

```
clear-to-close-copilot/
├── backend/                  Python API, ML and LLM services (Clean Architecture)
│   ├── src/clear_to_close/
│   │   ├── domain/           Business concepts and rules. No framework imports.
│   │   ├── application/      Use cases and ports (interfaces).
│   │   ├── infrastructure/   Database, ML, LLM, logging, configuration adapters.
│   │   └── api/              FastAPI: routers, schemas, middleware, error handlers.
│   ├── migrations/           Alembic database migrations.
│   └── tests/                Unit and integration tests.
├── frontend/                 React + TypeScript web app (feature-based structure).
├── docs/                     Architecture, ADRs, standards, schema, workflow.
├── .vscode/                  Shared editor settings, debug configs, extensions.
├── CLAUDE.md                 Rules for AI coding agents working in this repo.
├── DATA_POLICY.md            Synthetic-data and compliance rules.
└── SECURITY.md               Security practices.
```

## Documentation

| Document | What it covers |
| --- | --- |
| [docs/architecture.md](docs/architecture.md) | Layers, dependency rule, components, request flow |
| [docs/database-schema.md](docs/database-schema.md) | Tables, relationships, constraints, indexes |
| [docs/coding-standards.md](docs/coding-standards.md) | Python and TypeScript conventions, SOLID in practice |
| [docs/development-workflow.md](docs/development-workflow.md) | Branching, commits, reviews, definition of done |
| [docs/design-system.md](docs/design-system.md) | Colours, type, components, motion |
| [docs/adr/](docs/adr/) | Architecture Decision Records |
| [SECURITY.md](SECURITY.md) | Secrets, auth, input handling, LLM safety |
| [DATA_POLICY.md](DATA_POLICY.md) | Data rules every contributor must follow |

## Prerequisites (Windows)

| Tool | Version | Check |
| --- | --- | --- |
| Python | 3.11 or 3.12 | `py --version` |
| Node.js | 20 LTS or newer | `node --version` |
| Git | any recent | `git --version` |
| VS Code | latest | install the recommended extensions when prompted |

## Getting started

**Quickest way (Windows):** double-click `scripts\setup.cmd`. It checks Python, Node.js and Git
(and offers to install any that are missing), creates `.env` with a random API key, installs
all packages, creates the database, runs the tests and makes the first Git commit.
Then double-click `scripts\start-dev.cmd` to run the app. Details of each step follow.

### 1. Backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"

Copy-Item ..\.env.example ..\.env      # then edit values in .env
alembic upgrade head                    # creates data\ctc.db with the schema
python -m clear_to_close.cli.generate_data --reset   # 5,000 closed + 50 open orders around today
python -m clear_to_close.cli.train_models            # trains both models, scores open orders
uvicorn clear_to_close.api.main:create_app --factory --reload --port 8000
```

Open http://localhost:8000/docs for the interactive API documentation.

### 1b. Database on SQL Server LocalDB (one time)

Double-click `scripts\setup-sqlserver.cmd`. It first runs read-only checks (LocalDB instance,
version, permissions, ODBC driver, that the name `ClearToCloseCopilot` is free), asks for
confirmation, then creates that database, points `.env` at it and loads the synthetic data.
No other database is touched. See `docs/database-schema.md` for opening it in SSMS.

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### 3. Quality checks

```powershell
# backend (from backend\ with the venv active)
ruff check .
ruff format --check .
mypy src
pytest

# frontend (from frontend\)
npm run lint
npm run typecheck
npm run build
```

Or press **Ctrl+Shift+P → Tasks: Run Task** in VS Code and pick a task (needs the `.vscode`
folder from the editor setup below).

### 5. Optional: local AI model and risk explanation (ADR-0012)

Both are off by default; the app works exactly as before without them.

1. **Risk explanation, no model needed.** In `.env` set `CTC_RISK_EXPLANATION_ENABLED=true` and
   restart the backend. Each order page shows "Why this order is at risk", written by the
   offline engine.
2. **Local model (optional).** Install Ollama for Windows from ollama.com, then:

   ```powershell
   ollama pull qwen3:8b
   ```

   In `.env` set `CTC_LLM_PROVIDER=local` and `CTC_LLM_TIMEOUT_SECONDS=120`, then restart the
   backend. The AI features now show "Local model · qwen3:8b". If Ollama is not running they
   fall back to the offline engine on their own.

## Daily workflow

Setup is a one-time step. After that:

| You want to… | Do this |
| --- | --- |
| Start the app | Open the folder in VS Code — the app starts by itself (after the one-time editor setup below). Or press **Ctrl+Shift+B**, or double-click `scripts\start-dev.cmd`. |
| See a code change | Save the file. The backend restarts and the browser refreshes on their own. |
| Get new packages | Nothing to do: starting the app installs them. |
| Get database changes | Nothing to do: starting the app applies new migrations automatically. |
| Look at the data | SSMS → `(localdb)\MSSQLLocalDB` → Databases → `ClearToCloseCopilot` → Tables |
| Reset the data | **Ctrl+Shift+P → Tasks: Run Task → data: regenerate data and retrain** |
| Retrain the model | **Tasks: Run Task → model: retrain and re-score** |
| Refresh the demo to today (same orders and people, today's dates; do it on the demo morning) | App running, then double-click `scripts\demo-reset.cmd`, or **Tasks: Run Task → demo: reset data and warm up** |
| Share the app with teammates on the same network or VPN | Backend running, then double-click `scripts\share-on-network.cmd` and send them the **Network** link it prints (for example `http://10.8.0.18:4173`) |
| Warm up just before presenting | App running, then double-click `scripts\demo-warmup.cmd`, or **Tasks: Run Task → demo: warm up before presenting**. Opens the riskiest orders once so their explanations show instantly. |

### 4. Editor setup (one time)

`scripts\setup.cmd` copies the shared VS Code settings, tasks and pre-commit hooks from
`config/` into `.vscode/` and `.pre-commit-config.yaml` (see `config/README.md`). Optionally:

```powershell
# from the repository root, with the backend venv active
pre-commit install
```

Open the folder in VS Code and accept the recommended extensions.

## Project status

| Phase | Status |
| --- | --- |
| 0 — Foundation: architecture, standards, structure, cross-cutting concerns | Done |
| UI design direction “Approach” (docs/design-system.md) | Done |
| 1 — Synthetic data generator | Done |
| 2 — Feature pipeline and ML models | Done |
| 3 — Scoring, explanation and order APIs | Done |
| 4 — Approach screen, order dossier with what-if, Ctrl+K order search | Done |
| 5 — AI features: title commitment reader, email drafts, Ask the Copilot (ADR-0010) | Done |
| 5b — Local model (Ollama) and plain-English risk explanation, off by default (ADR-0012) | Done |
| 6 — Insights page, demo reset and warm-up | Done |
| 6b — Re-recorded demo video with the current theme | Planned |
