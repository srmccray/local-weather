---
id: 'TASK-0027'
title: "Track water-year precipitation against normal"
status: Proposed
created: 2026-12-24
target_bc: analytics
target_release: M6
slice_type: feat
persona: "Wren"
expected_lines: 250
dependencies:
  - TASK-0016
  - TASK-0025
governing_adrs:
  - ADR-0014
  - ADR-0022
governing_prds:
  - PRD-0007
governing_stories:
  - US-0027
mutation_scope:
  - src/analytics/water_year.py
---

# TASK-0027: Track water-year precipitation against normal

## Summary
Cumulative precipitation since October 1 (the PNW water year) from the CoCoRaHS Greenbank gauge with observed-station fallback, against the normal accumulation curve, with `% of normal to date` and wettest/driest-year context.

## Problem Statement & Context
Central Whidbey sits in the Olympic rain shadow; local rain totals differ a lot from Seattle and are a top question for the owner.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0027`](../../user_stories/accepted/us-0027-track-water-year-precipitation-against-normal.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Water year resets on October 1
  Given daily rainfall through September 30 and on October 1
  When the water-year endpoint is called for October 1
  Then the cumulative total equals October 1 rainfall only

Scenario: Percent of normal is reported
  Given 12.0 in observed and 10.0 in normal to date
  When the card renders
  Then it reads `120% of normal`
```

## Mutation Testing Scope
- Target module: `src/analytics/water_year.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Cumulative series is non-decreasing for any non-negative daily input.

## Scope & Architectural Invariants
- Target Bounded Context: `analytics` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 250
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
