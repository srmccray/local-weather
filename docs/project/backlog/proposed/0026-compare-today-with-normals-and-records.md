---
id: 'TASK-0026'
title: "Compare today with normals and records"
status: Proposed
created: 2026-12-24
target_bc: analytics
target_release: M6
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0016
  - TASK-0025
governing_adrs:
  - ADR-0014
  - ADR-0022
governing_prds:
  - PRD-0007
governing_stories:
  - US-0026
mutation_scope:
  - src/analytics/climate.py
---

# TASK-0026: Compare today with normals and records

## Summary
`GET /api/v1/climate/today` with the 1991-2020 normal high/low, record high/low and years, and today's departure; hero chips such as `+6 degF vs normal`; and a month chart of daily highs/lows against the normal band.

## Problem Statement & Context
Records come from the long Coupeville record (ACIS) and are labelled with station name and period of record.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0026`](../../user_stories/accepted/us-0026-compare-today-with-normals-and-records.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Departure from normal is shown
  Given a normal high of 46 degF and an observed high of 52
  When the hero renders
  Then a chip reads `+6 degF vs normal`

Scenario: A broken record is celebrated
  Given an observed high above the record for the date
  When the climate card renders
  Then it shows `New record (old: 55 degF, 1934)`
```

## Mutation Testing Scope
- Target module: `src/analytics/climate.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Departure sign matches comparison for any observed/normal pair.

## Scope & Architectural Invariants
- Target Bounded Context: `analytics` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
