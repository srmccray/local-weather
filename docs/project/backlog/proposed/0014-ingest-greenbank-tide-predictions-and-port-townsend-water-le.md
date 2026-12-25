---
id: 'TASK-0014'
title: "Ingest Greenbank tide predictions and Port Townsend water levels"
status: Proposed
created: 2026-12-24
target_bc: almanac
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0009
  - TASK-0011
governing_adrs:
  - ADR-0020
  - ADR-0022
governing_prds:
  - PRD-0006
governing_stories:
  - US-0014
mutation_scope:
  - src/almanac/tides.py
---

# TASK-0014: Ingest Greenbank tide predictions and Port Townsend water levels

## Summary
Add a NOAA CO-OPS adapter: high/low and 6-minute predictions for station `9447883` (Greenbank, Whidbey Island, ~2 km) for the next 30 days, refreshed daily, and observed water level from reference station `9444900` (Port Townsend) hourly. Expose `GET /api/v1/tides?days=`.

## Problem Statement & Context
CO-OPS needs no API key. Predictions are deterministic, so they are cheap to cache; observed levels compared with predictions reveal storm surge during king tides.

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0014`](../../user_stories/accepted/us-0014-ingest-greenbank-tide-predictions-and-port-townsen.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Tide extremes are served for today
  Given the recorded `9447883` prediction fixture
  When a client calls `GET /api/v1/tides?days=1`
  Then the response lists alternating high and low events with heights in metres relative to MLLW

Scenario: Surge is computed from observed minus predicted
  Given an observed water level 0.4 m above prediction at Port Townsend
  When the tides endpoint is called
  Then `surge_m` is 0.4 for that time
```

## Mutation Testing Scope
- Target module: `src/almanac/tides.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Extremes alternate high/low for any valid prediction series.

## Scope & Architectural Invariants
- Target Bounded Context: `almanac` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **Stations,** from the CO-OPS metadata API:
  - `9447883` "Green Bank" at 48.105,-122.570, on the east shore, with harmonic predictions; both `interval=hilo` and `interval=6` work.
  - `9444900` Port Townsend at 48.111,-122.760, with observed water level.
  - `9447952` Crescent Harbor, a backup.
- **Request:** `api/prod/datagetter?product=predictions&datum=MLLW&units=metric&time_zone=gmt&format=json&application=local-weather`. Fetch daily with `begin_date`/`range`, and confirm CO-OPS's per-request range limits at refinement.
