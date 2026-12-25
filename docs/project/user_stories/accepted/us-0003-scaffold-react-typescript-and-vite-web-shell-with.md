---
id: '0003'
title: "Scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness"
status: Accepted
created: 2026-12-24
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-03"
governing_prd: "PRD-0001"
scenarios:
  - "Shell renders and passes WCAG AA checks"
  - "Generated API types stay in sync"
---

# US-0003 — Scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness

## Governing PRD
- [`PRD-0001: Platform Foundation, Guardrails and Local Developer Experience`](../../product/accepted/prd-0001-platform-foundation-guardrails-and-local-developer-experienc.md)

## User Story

**As** Quinn,
**I want** scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness,
**So that** a clone-to-running stack in about two minutes, offline-capable tests, and the same gates locally as in CI.

## Acceptance Criteria

```gherkin
Scenario: Shell renders and passes WCAG AA checks
  Given the API and Vite dev server are running
  When a browser opens `/`
  Then the app shell renders the location title `Greenbank, WA` and axe reports 0 serious or critical violations

Scenario: Generated API types stay in sync
  Given the OpenAPI document exported from the FastAPI app
  When `uv run python scripts/export_openapi.py --check` runs and any web script regenerates `schema.generated.ts` from it
  Then the committed `web/openapi.json` matches the app and the web typecheck passes against the regenerated types
```
