---
id: 'TASK-0019'
title: "Render the 7-day outlook with NWS narrative and an alert banner"
status: Proposed
created: 2026-12-24
target_bc: web
target_release: M4
slice_type: feat
persona: "Wren"
expected_lines: 320
dependencies:
  - TASK-0012
  - TASK-0013
  - TASK-0017
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0005
governing_stories:
  - US-0019
mutation_scope:
  - web/src/outlook/weekScale.ts
---

# TASK-0019: Render the 7-day outlook with NWS narrative and an alert banner

## Summary
Day rows with icon, high/low range bars on a shared week scale, precipitation chance, and expandable NWS day/night narrative; an alert banner above the hero linking to full alert text; a link to the NWS Seattle Area Forecast Discussion.

## Problem Statement & Context
The range-bar week view (shared min/max across days) reads faster than separate numbers. Model spread from Open-Meteo vintages can shade uncertainty later.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0019`](../../user_stories/accepted/us-0019-render-the-7-day-outlook-with-nws-narrative-and-an.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Alert banner leads the page
  Given an active Coastal Flood Advisory
  When the dashboard renders
  Then a banner with the advisory headline appears above the hero and opens the full text

Scenario: Week range bars share one scale
  Given a week with lows from 34 to 41 and highs from 44 to 52
  When the outlook renders
  Then every bar is positioned on the same 34-52 degF scale
```

## Mutation Testing Scope
- Target module: `web/src/outlook/weekScale.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Range bars never overflow the shared scale for any week of finite values.

## Scope & Architectural Invariants
- Target Bounded Context: `web` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 320
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
