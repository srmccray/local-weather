---
id: 'TASK-0022'
title: "Compute sun, moon, daylight and golden hour locally"
status: Proposed
created: 2026-12-24
target_bc: almanac
target_release: M5
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0008
governing_adrs:
  - ADR-0022
  - ADR-0014
governing_prds:
  - PRD-0006
governing_stories:
  - US-0022
mutation_scope:
  - src/almanac/sun.py
---

# TASK-0022: Compute sun, moon, daylight and golden hour locally

## Summary
Pure `almanac` functions for sunrise/sunset, civil twilight, golden hour, day length and its day-over-day change, moon phase and illumination at the home location; `GET /api/v1/almanac?date=`; a sky card; and day/night theme switching at actual sunset.

## Problem Statement & Context
No provider is needed; compute with a vetted astronomy library or NOAA solar equations. Day-length change (+/- minutes per day) matters in PNW winters.

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0022`](../../user_stories/accepted/us-0022-compute-sun-moon-daylight-and-golden-hour-locally.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Solstice day length is shortest
  Given the home location
  When the almanac is requested for each day of December
  Then December 21 or 22 has the minimum day length

Scenario: Theme follows the real sunset
  Given the local time is 10 minutes after today's sunset
  When the dashboard loads with `System` theme
  Then the night theme is applied
```

## Mutation Testing Scope
- Target module: `src/almanac/sun.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Sunrise precedes sunset for any date at this latitude; day length is continuous across consecutive days.

## Scope & Architectural Invariants
- Target Bounded Context: `almanac` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
