# Development workflow

How the team (and AI agents) move work from idea to merged code.

## 1. Branching

| Branch | Purpose |
| --- | --- |
| `main` | Always runnable and demo-ready. Protected: changes only through pull requests. |
| `feature/<phase>-<short-name>` | One module or feature, e.g. `feature/p1-data-generator` |
| `fix/<short-name>` | Bug fixes |
| `docs/<short-name>` | Documentation-only changes |

Keep branches short-lived (one or two days) and rebase on `main` before opening a PR.

## 2. Commits

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <imperative summary, max 72 chars>

Optional body: why the change was made.
```

Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `build`, `ci`, `perf`.
Scopes: `domain`, `app`, `infra`, `api`, `db`, `ml`, `llm`, `web`, `docs`.

Example: `feat(api): add risk queue endpoint with tier filter`

## 3. The build loop for each module

1. **Plan** — confirm the module's scope against the project document and `docs/architecture.md`.
2. **Branch** — `git switch -c feature/pN-name`.
3. **Domain and ports first**, with unit tests.
4. **Use case**, with unit tests using fakes.
5. **Adapter and API**, with integration tests.
6. **Run all checks** (below). Fix everything before review.
7. **Review** — a teammate (or the lead) reviews the diff in VS Code or GitHub.
8. **Merge** to `main`, then update `README.md` project status.

## 4. Checks before every push

```powershell
# backend
ruff check . ; ruff format --check . ; mypy src ; pytest
# frontend
npm run lint ; npm run typecheck ; npm run build
```

`pre-commit install` runs the fast checks automatically on `git commit`.

## 5. Definition of done

A change is done when:

- [ ] It follows the layer rules and coding standards.
- [ ] New logic has tests; all tests pass.
- [ ] Lint, format and type checks pass.
- [ ] Errors use the `AppError` hierarchy; important events are logged.
- [ ] No secrets, real data or debug output are committed.
- [ ] Documentation and ADRs are updated where behaviour or decisions changed.
- [ ] It has been reviewed by someone other than the author (human review for AI-written code).

## 6. Working with AI coding agents

- Agents follow `CLAUDE.md` at the repository root. Keep it current.
- Give one module per request, referencing the relevant docs section.
- Review every generated file before committing; the human reviewer is accountable.
- Never paste real client or production data, logs or screenshots into an AI tool.

## 7. Hackathon rules that affect the workflow

- Work happens outside office hours only.
- The repository is pushed to the AAPNA GitHub organisation for submission.
- All code, assets and IP belong to AAPNA.
