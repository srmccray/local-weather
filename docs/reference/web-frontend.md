# Reference: Web Frontend

The dashboard is a React 18 + strict TypeScript + Vite single-page app in `web/` (ADR-0016).

| Command (from repo root) | Purpose |
|---|---|
| `npm --prefix web ci --ignore-scripts` | Install exact-pinned dependencies (`web/.npmrc` sets `ignore-scripts`, `save-exact`) |
| `npm --prefix web run dev` | Vite on `:5173`, proxying `/api` and `/healthz` to the API on `:8100` |
| `uv run python scripts/export_openapi.py` | Write `web/openapi.json` from the FastAPI app (`--check` fails if stale) |
| `npm --prefix web run generate:api` | Regenerate `web/src/api/dist/schema.generated.ts` from `web/openapi.json`. Every other web script runs it first |
| `npm --prefix web run lint` / `typecheck` / `test` / `build` | ESLint, `tsc --noEmit`, Vitest, production build |
| `npm --prefix web run test:e2e` | Playwright (Pixel 7 + desktop Chromium) with axe WCAG AA checks; starts the API and Vite itself |

## Conventions

- **Tokens only.** Components use the semantic custom properties in `web/src/styles/tokens.css` (`--surface-*`, `--text-*`, `--status-*`, `--space-*`, `--z-*`). `platform-ci invariants` fails on undefined `var(--token)` references.
- **One stylesheet per domain** under `web/src/styles/`, each well under 300 lines.
- **Day/night themes.** The night palette applies under `prefers-color-scheme: dark` unless `data-theme="day"` is set on `<html>`; `data-theme="night"` forces it. TASK-0022 switches it at the real local sunset.
- **SI in, US units out.** API values are SI; convert only in `web/src/lib/format.ts` (ADR-0022). Missing values render as `—`, never `0`.
- **Generated API types.** Import types from `src/api/dist/schema.generated.ts` through `src/api/client.ts`.
  - The file is a git-ignored build artifact. `dev`, `build`, `typecheck`, `lint` and `test` all regenerate it from the committed `web/openapi.json`, so it cannot drift.
  - `web/openapi.json` itself is drift-checked by `uv run python scripts/export_openapi.py --check` in pre-push and CI.
  - It stopped being committed when it outgrew the 500-line limit (ADR-0002), which every new endpoint would otherwise hit. It lives under `dist/`, which the platform-ci and spec-ops file-limit scanners skip as build output.
- **Authenticated calls.** Use `apiFetch` from `src/api/session.ts`. It sends cookies, adds `X-CSRF-Token` on unsafe methods, and coalesces concurrent `401`s into one refresh. See [Owner Sign-In](owner-sign-in.md).
