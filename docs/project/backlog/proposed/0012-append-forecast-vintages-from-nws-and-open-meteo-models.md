---
id: 'TASK-0012'
title: "Append forecast vintages from NWS and Open-Meteo models"
status: Proposed
created: 2026-12-24
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 350
dependencies:
  - TASK-0009
  - TASK-0011
governing_adrs:
  - ADR-0023
  - ADR-0020
  - ADR-0022
governing_prds:
  - PRD-0004
governing_stories:
  - US-0012
mutation_scope:
  - src/forecasts/vintages.py
---

# TASK-0012: Append forecast vintages from NWS and Open-Meteo models

## Summary
Store each forecast issuance as an immutable vintage `(source, model, issued_at, valid_at, variable, value)`: NWS hourly/grid (deduplicated by `updateTime`) and Open-Meteo `best_match`, `gfs_hrrr`, `ecmwf_ifs025`, `gem_hrdps_continental`. Expose `GET /api/v1/forecast/hourly` (latest vintage) and `GET /api/v1/forecast/daily`.

## Problem Statement & Context
Keeping vintages, not just the latest forecast, enables forecast-verification analytics later (PRD-0008). Retention and pruning are handled by TASK-0034 (ADR-0018).

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0012`](../../user_stories/accepted/us-0012-append-forecast-vintages-from-nws-and-open-meteo-m.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: A new NWS issuance appends a vintage
  Given a stored vintage with `updateTime` T1
  When a payload with `updateTime` T2 > T1 is collected
  Then two vintages exist and `/forecast/hourly` serves T2

Scenario: An unchanged issuance is not duplicated
  Given a stored vintage with `updateTime` T1
  When the same payload is collected again
  Then still one vintage exists
```

## Mutation Testing Scope
- Target module: `src/forecasts/vintages.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Latest-vintage selection returns the max `issued_at` for any shuffled set of vintages.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **Open-Meteo models:** `best_match`, `gfs_hrrr` (3 km HRRR), `ecmwf_ifs025` (the old `ecmwf_ifs` name is wrong) and `gem_hrdps_continental` (2.5 km Canadian HRDPS, strong over the Salish Sea) all returned data for 48.09,-122.58 in one multi-model request. Per-model columns are suffixed, e.g. `temperature_2m_gfs_hrrr`.
- **Open-Meteo terms:** the free tier is non-commercial only and allows under 10,000 calls a day, 5,000 an hour and 600 a minute. One multi-model call every 3 h is about 8 calls a day.
- **NWS:** use the raw gridpoint (`/gridpoints/SEW/121,92`) for hourly variables, and dedupe vintages by its `updateTime`. `/forecast` supplies the narrative periods TASK-0019 needs.
- **Volume:** SPIKE-0002 measured about 6 MB a month for one 156-period vintage an hour. Four Open-Meteo models every 3 h adds about the same again, before TASK-0034's pruning.
