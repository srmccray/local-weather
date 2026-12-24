---
id: 'TASK-0018'
title: "Render the next-48-hours chart with temperature, rain and wind"
status: Proposed
created: 2026-12-24
target_bc: web
target_release: M4
slice_type: feat
persona: "Quinn"
expected_lines: 350
dependencies:
  - TASK-0012
  - TASK-0017
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0005
governing_stories:
  - US-0018
mutation_scope:
  - web/src/charts/hourlyScale.ts
---

# TASK-0018: Render the next-48-hours chart with temperature, rain and wind

## Summary
Zero-dependency SVG chart over the latest hourly vintage: temperature and dew point lines, precipitation probability bars with QPF labels, wind/gust band with direction arrows, night shading from sunrise/sunset, and a `next rain` sentence (e.g. `Rain likely after 3 PM`).

## Problem Statement & Context
Reuse movie-ranking's SVG/rAF math primitives and motion tokens (TASK-0080, TASK-0072). Touch targets and a scrubbable crosshair must work on mobile.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0018`](../../user_stories/accepted/us-0018-render-the-next-48-hours-chart-with-temperature-ra.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Chart summarizes the next rain
  Given a forecast with 70% probability starting at 15:00 local
  When the dashboard renders
  Then the caption reads `Rain likely after 3 PM` and the bar at 15:00 is labelled 70%

Scenario: Chart is keyboard scrubbable
  Given the chart has focus
  When the user presses the right arrow
  Then the crosshair advances one hour and the readout is announced
```

## Mutation Testing Scope
- Target module: `web/src/charts/hourlyScale.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Scale mapping is monotonic for any domain with min < max.

## Scope & Architectural Invariants
- Target Bounded Context: `web` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
