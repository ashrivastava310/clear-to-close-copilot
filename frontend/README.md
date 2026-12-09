# Frontend — Clear-to-Close Copilot

React 18 + TypeScript (strict) + Vite, organised by feature (ADR-0007).

```
src/
├── app/                 App shell: providers, router, layout, error boundary wiring
├── features/            One folder per feature; public surface in index.ts
│   └── system-status/   Reference feature: API call → query hook → component
├── shared/
│   ├── api/             httpClient (the only fetch), ApiError (problem+json)
│   ├── config/          validated environment variables
│   └── ui/              shared components (ErrorBoundary, ErrorMessage)
└── styles/
```

Environment variables come from the repository root `.env` (`VITE_API_BASE_URL`,
`VITE_API_KEY`).

| Command | Purpose |
| --- | --- |
| `npm run dev` | Dev server on http://localhost:5173 |
| `npm run lint` | ESLint (strict, type-aware) |
| `npm run typecheck` | TypeScript |
| `npm test` | Unit tests (Vitest) |
| `npm run build` | Production build |

## Adding a feature

1. Create `src/features/<feature-name>/` with `api.ts`, a `use<Thing>.ts` query hook,
   components, and `index.ts` exporting only what other code needs.
2. Add its route in `src/app/router.tsx`.
3. Never call `fetch` directly; use `http` from `@/shared/api/httpClient`.
