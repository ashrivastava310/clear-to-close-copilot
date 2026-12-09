# Frontend — Clear-to-Close Copilot

React 18 + TypeScript (strict) + Vite, organised by feature (ADR-0007).

```
src/
├── app/                 App shell: providers, router, crimson band layout, Briefing
├── features/            One folder per feature; public surface in index.ts
│   ├── approach/        Approach screen (placeholder until the scoring API lands)
│   ├── design-kit/      Living design reference at /kit
│   └── system-status/   Reference feature: API call → query hook → component
├── shared/
│   ├── api/             httpClient (the only fetch), ApiError (problem+json)
│   ├── config/          validated environment variables
│   ├── lib/             risk vocabulary (tiers, causes, thresholds)
│   └── ui/              Button, RiskBadge, RiskValue, CauseTag, Logo, ErrorMessage…
└── styles/              tokens.css (design tokens) and global.css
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
4. Style with a CSS Module next to the component, using tokens from `styles/tokens.css` only.
5. Put the page's briefing in the crimson band with `<BandContent><Briefing … /></BandContent>`.

Design rules: `../docs/design-system.md`. Fonts are self-hosted from npm (OFL); no CDN.
