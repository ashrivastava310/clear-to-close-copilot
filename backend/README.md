# Backend — Clear-to-Close Copilot

FastAPI service organised by Clean Architecture. See the repository root `README.md` for
setup and `../docs/architecture.md` for the design.

```
src/clear_to_close/
├── domain/            enums, value objects (RiskTier, DelayProbability), domain errors
├── application/       ports (Clock, UnitOfWork, HealthProbe), use cases, app errors
├── infrastructure/    config, logging, persistence (SQLAlchemy models, UoW), clock
└── api/               app factory, routers, schemas, middleware, errors, security
migrations/            Alembic migrations
tests/unit/            fast tests, no I/O
tests/integration/     database and HTTP tests
```

Run (from this folder, venv active):

```powershell
alembic upgrade head
uvicorn clear_to_close.api.main:create_app --factory --reload --port 8000
```
