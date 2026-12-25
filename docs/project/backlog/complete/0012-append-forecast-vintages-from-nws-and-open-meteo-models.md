---
id: 'TASK-0012'
title: "Append NWS gridpoint forecast vintages and serve the latest forecast"
status: Complete
prs: ["#32"]
created: 2026-12-24
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - TASK-0009
  - TASK-0011
  - TASK-0039
governing_adrs:
  - ADR-0023
  - ADR-0020
  - ADR-0022
  - ADR-0026
governing_prds:
  - PRD-0004
governing_stories:
  - US-0012
mutation_scope:
  - src/forecasts/vintages.py
---

# TASK-0012: Append NWS gridpoint forecast vintages and serve the latest forecast

## Summary
Refinement split this task in two. This slice delivers the vintage store, the NWS gridpoint vintage and the owner-only forecast routes. Open-Meteo's four models are TASK-0049.

**`src/forecasts/vintages.py`** (pure)
- `ForecastHour(valid_at, temperature_c, dewpoint_c, humidity_pct, wind_speed_ms, wind_gust_ms, wind_dir_deg, precip_probability_pct, precip_mm, sky_cover_pct)`. Units are SI and times UTC (ADR-0022).
- `Vintage(source, model, issued_at, hours)`.
- `expand_grid(layer, unit)` turns NWS gridpoint layers into hourly values.
  - Each `validTime` is an ISO-8601 interval such as `2026-12-25T12:00:00+00:00/PT5H`, and a level value repeats over every hour of its interval.
  - Interval totals (`quantitativePrecipitation`, per 6 h) are split evenly across their hours, so hourly sums are preserved.
  - Units are converted from `wmoUnit:*`: `km_h-1` becomes m/s; `degC`, `percent`, `mm` and `degree_(angle)` pass through. An unknown unit raises.
- `latest(vintages)` returns the maximum `issued_at`, ties broken by `fetched_at`.
- `daily_summary(hours, zone)` rolls hours up into local-day min/max temperature, total precipitation and maximum PoP, using `America/Los_Angeles` and absolute-UTC arithmetic across DST.

**Storage** (migration `0002_forecast_vintages`, `src/forecasts/store.py`)
- `forecast_vintages(id, source, model, issued_at, fetched_at)` is unique on `(source, model, issued_at)`.
- `forecast_hours(vintage_id, valid_at, …value columns)`.
- It is wide (one row per valid hour), not long per variable, so it is about 10× smaller. 156 hours a vintage, every hour, is ~110k rows a month before TASK-0034.
- `append(vintage)` inserts at most once. An `issued_at` already stored is a no-op that returns `inserted=False` (dedupe on NWS `updateTime`).
- Append-only (ADR-0023): no update path.

**Provider:** `NwsAdapter.gridpoint()` fetches `/gridpoints/SEW/121,92` with the existing User-Agent and `If-Modified-Since`. A `304` means no new vintage. Record a trimmed fixture `gridpoints.json` (2 days of layers) from the real payload. The grid is town-level and public.

**Collector**
- A new source `nws-forecast` (cadence 1 h) in `scheduler_policy.SOURCES`, collected in the same invocation, with the raw payload archived under `raw/nws/` like observations.
- `collect()` dispatches on the source name through a small registry, instead of raising for anything but observations.
- `/api/v1/freshness` lists it, measured by the newest `issued_at`.

**API** (owner-only router from TASK-0039)
- `GET /api/v1/forecast/hourly?source=nws&hours=48` returns the latest vintage's hours from now: `issued_at`, `source`, `model`, `hours[]`.
- `GET /api/v1/forecast/daily?source=nws` returns `daily_summary` of the latest vintage for the next 7 local days.
- An unknown source answers `422`. No vintage yet answers `404` Problem Details.

**Docs:** add both routes to `docs/reference/api-endpoints.md`, the new source to `docs/reference/collector.md`, and the tables to `docs/reference/observation-store.md`. Regenerate `web/openapi.json`.

## Problem Statement & Context
Keeping every issuance, not just the latest forecast, enables forecast verification later (PRD-0008). Pruning to verification lead times is TASK-0034 (ADR-0018). The raw gridpoint (not `/forecast/hourly`) carries the full variable set and an `updateTime` to dedupe on (sampled 2026-12-25: 174 KB, 65 temperature intervals over `P7DT13H`).

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0012`](../../user_stories/accepted/us-0012-append-forecast-vintages-from-nws-and-open-meteo-m.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes are verified through `collect()`, the HTTP routes and the store's public methods, with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD (`pytest-bdd`) and property tests pass, and migrations upgrade on SQLite and Postgres URLs.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: A new NWS issuance appends a vintage
  Given a stored NWS vintage with `updateTime` T1
  When a gridpoint payload with `updateTime` T2 > T1 is collected
  Then two vintages exist and `/api/v1/forecast/hourly?source=nws` serves T2
```

```gherkin
Scenario: An unchanged issuance is not duplicated
  Given a stored NWS vintage with `updateTime` T1
  When the same payload is collected again (or the API answers 304)
  Then still one vintage exists and the run reports 0 inserted
```

```gherkin
Scenario: Hourly values come out in SI units for every hour of each interval
  Given the recorded gridpoint fixture
  When it is collected
  Then the first hour's wind speed is the fixture's km/h value divided by 3.6, a 6-hour precipitation total is split over its 6 hours, and every valid hour appears once
```

```gherkin
Scenario: The daily forecast rolls up local days
  Given the recorded gridpoint fixture
  When `/api/v1/forecast/daily?source=nws` is called by the owner
  Then each day's min and max temperature and precipitation total match the hourly values within that America/Los_Angeles day
```

## Mutation Testing Scope
- Target module: `src/forecasts/vintages.py`.
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009). Add it to `only_mutate` and its property test to the test selection.

## Hypothesis Invariant Properties
- `latest()` returns the maximum `issued_at` for any shuffled list of vintages.
- `expand_grid` preserves interval totals: the sum of the hourly values equals the sum of the interval values, for generated intervals.
- `expand_grid` gives every hour exactly one value. Level values are constant within their interval.
- `daily_summary` covers each local day once, including the DST transition days (23 or 25 hours).

## Scope & Architectural Invariants
- Target bounded context: `forecasts`, with the adapter method in `providers` and the registry change in `ingestion`.
- estimated_lines: 380.
- Touched source files stay strictly under 500 lines (ADR-0002). `providers/nws.py` is 154 lines, so the grid normalization goes in `forecasts/vintages.py`, not the adapter.
- One database wake per hour still (ADR-0018): forecast and observations are written in the same collector invocation.

## Completion Evidence (2026-12-25)

Shipped in #32 (deploy run 51836515398), plus the clock fix #34. The deploy skipped Alembic, because platform-ci only watched `alembic/**` and this repo's migrations live in `src/observations/migrations`. A manual `workflow_dispatch` (run 51837286399) applied 0002 and 0003, and platform-ci v0.4.0 (TASK-0034) adds the `migrations-dir` input that prevents a repeat.

- **Prod:** the 19:36 UTC collection after the migration stored the NWS vintage issued `2026-12-25T18:26:52Z`. `hourly.json` serves its next 48 hours.
- **Tests:** 4 BDD scenarios through `collect()` and the owner routes, plus properties for interval expansion, `latest`, `upcoming` and DST-safe daily rollups. The properties caught a crash on a grid with a missing layer; it now yields nulls.
- **Mutation:** `forecasts/vintages.py` killed 145 of 158 mutants (92%).
- **Design note:** ADR-0014 forbids `forecasts` and `observations` from importing each other. The shared `MetaData` and `UtcDateTime` moved to `core.sql`, and `ingestion` writes the run ledger.
