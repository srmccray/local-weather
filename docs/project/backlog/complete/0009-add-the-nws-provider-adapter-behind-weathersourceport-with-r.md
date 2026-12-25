---
id: 'TASK-0009'
title: "Add the NWS provider adapter behind WeatherSourcePort with recorded fixtures"
status: Complete
prs:
  - '4'
created: 2026-12-24
target_bc: providers
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - TASK-0001
governing_adrs:
  - ADR-0020
  - ADR-0022
  - ADR-0014
governing_prds:
  - PRD-0004
governing_stories:
  - US-0009
mutation_scope:
  - src/providers/nws_normalize.py
---

# TASK-0009: Add the NWS provider adapter behind WeatherSourcePort with recorded fixtures

## Summary
Define provider ports (`ObservationSource`, `ForecastSource`, `AlertSource`) and an `httpx` NWS adapter for `/points`, `/gridpoints/SEW/121,92` (forecast, forecast/hourly, raw grid), `/stations/{id}/observations`, and `/alerts/active?zone=`. Normalize to SI units, UTC, and per-value provenance. Ship a deterministic fake replaying recorded JSON fixtures.

## Problem Statement & Context
NWS requires a descriptive `User-Agent`, honours `If-Modified-Since`/`Expires`, and returns QC flags per value. Nearby stations: `K0S9` (Port Townsend), `KNUW` (Whidbey NAS), `KPAE` (Everett) and CWOP sites `C1035`, `C5456`. Radar is `KATX` on Camano Island.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0009`](../../user_stories/accepted/us-0009-add-the-nws-provider-adapter-behind-weathersourcep.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Adapter normalizes an NWS observation
  Given the recorded `K0S9` latest-observation fixture
  When the fake adapter fetches the latest observation
  Then temperature is in degC, wind in m/s, the timestamp is UTC, and the source is `nws:K0S9`

Scenario: Missing values stay missing
  Given a fixture where `windGust.value` is null
  When the observation is normalized
  Then gust is `None`, never `0`
```

## Mutation Testing Scope
- Target module: `src/providers/nws_normalize.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Unit conversion: for any finite input, km/h -> m/s -> km/h round-trips within 1e-9.

## Scope & Architectural Invariants
- Target Bounded Context: `providers` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 380
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Group B, PR #4, commit `a16b0a0`. `NwsAdapter` sits behind the provider ports with If-Modified-Since caching; the recorded fixtures are packaged and replayed over loopback.
