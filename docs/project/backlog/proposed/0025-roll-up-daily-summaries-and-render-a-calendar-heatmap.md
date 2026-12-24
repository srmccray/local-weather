---
id: 'TASK-0025'
title: "Roll up daily summaries and render a calendar heatmap"
status: Proposed
created: 2026-12-24
target_bc: analytics
target_release: M6
slice_type: feat
persona: "Wren"
expected_lines: 350
dependencies:
  - TASK-0010
  - TASK-0016
governing_adrs:
  - ADR-0014
  - ADR-0016
  - ADR-0022
governing_prds:
  - PRD-0007
governing_stories:
  - US-0025
mutation_scope:
  - src/analytics/rollups.py
---

# TASK-0025: Roll up daily summaries and render a calendar heatmap

## Summary
Daily rollups in the home timezone (high, low, mean, precipitation, max gust, heating/cooling degree days) recomputed after each collection; `GET /api/v1/history/daily`; and a year calendar heatmap (temperature anomaly or rain) reusing movie-ranking's ActivityHeatmap pattern.

## Problem Statement & Context
Local-day boundaries must follow America/Los_Angeles, including DST transition days of 23 and 25 hours.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0025`](../../user_stories/accepted/us-0025-roll-up-daily-summaries-and-render-a-calendar-heat.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: DST day rolls up 23 hours
  Given hourly observations across the March DST change
  When the rollup runs
  Then that local day aggregates 23 hourly samples

Scenario: Heatmap cells open the day
  Given a year of rollups
  When the user selects a cell
  Then a drawer shows that day's high, low, rain and gust
```

## Mutation Testing Scope
- Target module: `src/analytics/rollups.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- For any hourly series, daily high >= mean >= low.

## Scope & Architectural Invariants
- Target Bounded Context: `analytics` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
