---
id: 'TASK-0115'
title: "Paint the dashboard only once the hero is whole"
status: Complete
prs: ["#100"]
created: 2026-12-28
target_bc: web
target_release: M9
slice_type: fix
persona: "Wren"
expected_lines: 80
dependencies:
  - TASK-0073
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0073
mutation_scope: []
---

# TASK-0115: Paint the dashboard only once the hero is whole

## Summary
`useFirstPaint` (TASK-0073) also waits for `nowcast.json`, `climate.json` and `planner.json`, still capped at 1.5 s. The hero's skeleton also waits for `climate.json`, for when the cap fires first.

## Problem Statement & Context
Since Group V, two CI-only failures have recurred: the header pill check (#95, #97), and the lab CLS check at 0.24 (#97). Both come from the hero growing after first paint.
- **The CLS.** The dashboard showed once `now`, `alerts` and `hourly` had settled, but the hero kept its short skeleton until `nowcast.json` arrived. On a phone that pushed the 48-hour card below the fold. The log reads `y430→0`, because layout-shift rects are clipped to the viewport.
- **The pill.** A late `climate.json` added the 24 px "vs normal" line. After scrolling to Coast the hero had only 9 px to spare, so it fell back under the sticky line.

## Definition of Done (Blackbox Frontdoor TDD)
- Playwright:
  - With `climate.json` and `planner.json` delayed 1.5 s, the hero and 7-day card keep their first-paint heights and the pill still shows. This fails without the fix.
  - `perf.spec` passes repeatedly.
- Vitest: `useFirstPaint` waits for all six files.

## Acceptance Criteria

```gherkin
Scenario: A slow climate file never moves the page
  Given climate.json and planner.json arrive 1.5 s after the rest
  When the dashboard first paints
  Then the hero and the 7-day card never change height afterwards
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; checked in Vitest and Playwright.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 80 lines.
- No new dependencies (ADR-0016).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [TASK-0073](../complete/0073-front-end-performance-budget-in-ci.md) and its perf spec.

## Completion Evidence (2026-12-28)

Shipped in #100 (`fix(web): paint the dashboard only once the hero is whole`). Deployed by the main-branch pipeline on 2026-12-28.

- **Cause.** Late `climate.json` and `nowcast.json` data grew the hero after first paint, which caused the CLS and header-pill flakes.
- **Tests.** `e2e/layout.spec.ts`, "late climate and planner files never grow the cards after first paint", fails without the fix. After it, the lab perf test passed 16 of 16 (it had failed 1 in 8).
