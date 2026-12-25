---
id: 'TASK-0016'
title: "Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge"
status: Proposed
created: 2026-12-24
target_bc: ingestion
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 350
dependencies:
  - TASK-0010
governing_adrs:
  - ADR-0020
  - ADR-0023
  - ADR-0018
  - ADR-0024
governing_prds:
  - PRD-0007
governing_stories:
  - US-0016
mutation_scope:
  - src/ingestion/backfill_plan.py
---

# TASK-0016: Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge

## Summary
Add an operator command `uv run python scripts/backfill.py` (and an idempotent Lambda job) that loads: Open-Meteo ERA5 for the home grid cell (1940-present; daily summaries into Neon, hourly kept gzip-compressed in the S3 archive only, ADR-0018), ACIS daily records and 1991-2020 normals for `COUPEVILLE 1 S` (USC00451783, 1895-2020), and daily precipitation from CoCoRaHS `GREENBANK 0.8 W` (US1WAIS0022, 2011-present).

## Problem Statement & Context
Accumulation starts today, so history makes the climate views useful from day one. ERA5 is reanalysis, not a station: label it as modelled.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0016`](../../user_stories/accepted/us-0016-backfill-history-from-era5-acis-coupeville-records.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Backfill is resumable and idempotent
  Given a backfill interrupted after 1990
  When the command is rerun
  Then it resumes at 1991 and the final row counts equal an uninterrupted run

Scenario: Sources are labelled by kind
  Given a completed backfill
  When querying daily history for 2020-01-01
  Then ERA5 rows are marked `modelled`, ACIS and CoCoRaHS rows `observed`
```

## Mutation Testing Scope
- Target module: `src/ingestion/backfill_plan.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Chunk planning covers any date range exactly once with no gaps or overlaps.

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **ERA5:** `archive-api.open-meteo.com` snaps 48.09,-122.58 to a cell centred at 48.05,-122.50 (elevation 97 m), a 0.25° cell that includes water. Evaluate `models=era5_land` (0.1°) for temperature at refinement, and record which model fed each row.
- **COUPEVILLE 1 S** (`USC00451783`): ACIS reports valid dates **1895-11-01 to 2020-08-31**, so the station is no longer reporting. Records and the 1991-2020 normals are frozen; post-2020 history comes from ERA5 and CoCoRaHS.
- **CoCoRaHS `GREENBANK 0.8 W`** (`US1WAIS0022`) is served by ACIS (`StnData`, element `pcpn`) from 2011-07-01 to yesterday. No separate CoCoRaHS integration is needed.
