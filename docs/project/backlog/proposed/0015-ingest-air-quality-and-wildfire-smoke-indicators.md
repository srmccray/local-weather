---
id: 'TASK-0015'
title: "Ingest air quality and wildfire smoke indicators"
status: Proposed
created: 2026-12-24
target_bc: observations
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 220
dependencies:
  - TASK-0010
  - TASK-0011
governing_adrs:
  - ADR-0020
  - ADR-0022
governing_prds:
  - PRD-0004
governing_stories:
  - US-0015
mutation_scope:
  - src/observations/aqi.py
---

# TASK-0015: Ingest air quality and wildfire smoke indicators

## Summary
Collect hourly US AQI, PM2.5 and PM10 from the Open-Meteo air-quality API (no key) and, when `AIRNOW_API_KEY` is configured in SSM, the nearest AirNow reporting area. Expose `GET /api/v1/air-quality` with the EPA category and colour.

## Problem Statement & Context
Late-summer wildfire smoke is the main air-quality risk on Whidbey. PurpleAir sensors nearby are a future option (paid API points).

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0015`](../../user_stories/accepted/us-0015-ingest-air-quality-and-wildfire-smoke-indicators.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: AQI maps to the EPA category
  Given an Open-Meteo fixture with US AQI 151
  When a client calls `GET /api/v1/air-quality`
  Then the category is `Unhealthy` with colour `#FF0000`

Scenario: AirNow is optional
  Given no AirNow key configured
  When the collector runs
  Then only Open-Meteo is collected and the run succeeds
```

## Mutation Testing Scope
- Target module: `src/observations/aqi.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- AQI category boundaries: for any integer AQI 0-500, exactly one category applies and categories are monotonic.

## Scope & Architectural Invariants
- Target Bounded Context: `observations` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 220
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **Open-Meteo air quality** (CAMS) returns `us_aqi`, `pm2_5` and `pm10` hourly for the town point with no key, under the same non-commercial limits as forecasts.
- **AirNow:** AirNow observations update hourly. AirNow asks callers to cache and not loop over areas. A key exhausted within an hour returns nothing until the next hour; one client library reports 500 requests an hour per key. One call an hour is well inside that.
- **Owner decision (2026-12-25): include AirNow.** It is free; the key is registered by the owner at docs.airnowapi.org (agreeing to the EPA AirNow Data Use Guidelines) and stored as SSM SecureString `/local-weather/prod/AIRNOW_API_KEY`. Without the key the task still ships with Open-Meteo alone.
