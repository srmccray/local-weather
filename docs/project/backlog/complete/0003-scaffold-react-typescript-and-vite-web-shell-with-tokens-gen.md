---
id: 'TASK-0003'
title: "Scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness"
status: Complete
prs:
  - '3'
created: 2026-12-24
target_bc: web
target_release: M1
slice_type: feat
persona: "Quinn"
expected_lines: 350
dependencies:
  - TASK-0001
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0001
governing_stories:
  - US-0003
mutation_scope:
  - web/src/lib/format.ts
---

# TASK-0003: Scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness

## Summary
Create `web/` (React 18, strict TypeScript, Vite on `:5173` proxying `/api` to `:8100`), a semantic design-token stylesheet with day/night themes, `openapi-typescript` generated types, Vitest, and Playwright with `@axe-core/playwright`. Render an app shell with a `/healthz`-backed status chip.

## Problem Statement & Context
Reuse movie-ranking-v2's web toolchain versions and its lessons: exact-pinned deps, `.npmrc` `ignore-scripts=true`, one stylesheet per domain under `web/src/styles/` (<300 lines each), and `--z-*`/surface tokens from day one.

- Governing PRD: [`PRD-0001: Platform Foundation, Guardrails and Local Developer Experience`](../../product/accepted/prd-0001-platform-foundation-guardrails-and-local-developer-experienc.md)
- Governing story: [`US-0003`](../../user_stories/accepted/us-0003-scaffold-react-typescript-and-vite-web-shell-with.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Shell renders and passes WCAG AA checks
  Given the API and Vite dev server are running
  When a browser opens `/`
  Then the app shell renders the location title `Greenbank, WA` and axe reports 0 serious or critical violations

Scenario: Generated API types stay in sync
  Given the OpenAPI document exported from the FastAPI app
  When running `npm --prefix web run generate:api`
  Then `git diff --exit-code web/src/api/schema.generated.ts` passes
```

## Mutation Testing Scope
- Target module: `web/src/lib/format.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- fast-check style table tests: unit formatting of any finite temperature is idempotent and never emits `NaN`.

## Scope & Architectural Invariants
- Target Bounded Context: `web` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Group A, PR #3, commit `058d858`. The React 18/TypeScript/Vite shell has semantic day and night tokens, generated OpenAPI types (`export_openapi.py --check`) and Playwright with axe on Pixel 7 and desktop; it is axe AA clean in both themes.
