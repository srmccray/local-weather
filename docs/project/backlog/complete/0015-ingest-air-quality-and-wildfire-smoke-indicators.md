---
id: 'TASK-0015'
title: "Ingest air quality and wildfire smoke indicators"
status: Complete
prs: ["#41"]
created: 2026-12-24
target_bc: observations
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 360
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
Collect hourly US AQI, PM2.5 and PM10 for the town point from the Open-Meteo air-quality API (CAMS, no key). When `AIRNOW_API_KEY` is configured, also collect the current AirNow monitor readings within 50 miles. Serve the owner `GET /api/v1/air-quality` with the EPA category and colour, and publish `air.json`.

**AirNow moved:** the `aq/observation/latLong/current` service in the original plan was **retired on 2026-10-01**; it now answers with a `WebServiceError`. The replacement is `aq/observation/current/ziplatlong/?format=application/json&latitude=&longitude=&API_KEY=`, verified 2026-12-25 with the stored key. It returns one row per pollutant from the closest monitor, with `parameterName` (`PM2.5`, `OZONE`, `PM10`), `nowcastAQI`, `aqiCategoryName`, `siteID`, `siteName`, `dateObserved`, `hourObserved` and `localTimeZone`. The lookup boundary is a fixed 50 miles.

**Providers** (`src/providers/air_quality.py`, raw JSON)
- `OpenMeteoAirAdapter.hourly()` requests `us_aqi`, `pm2_5`, `pm10`, `us_aqi_pm2_5` and `us_aqi_pm10` with `past_days=1&forecast_days=2` at the town point.
- `AirNowAdapter.current()`, at the town point.
- **The key is a secret:** it is sent as a query parameter, so the adapter's archive URL and every log line drop `API_KEY`. A test asserts that the archived batch and the logs never contain the key.
- Fixtures: `open_meteo_air/air_quality.json` and `airnow/current.json`.

**Domain** (`src/observations/aqi.py`, pure)
- `CATEGORIES`, the EPA bands:
  - 0–50 Good `#00E400`
  - 51–100 Moderate `#FFFF00`
  - 101–150 Unhealthy for Sensitive Groups `#FF7E00`
  - 151–200 Unhealthy `#FF0000`
  - 201–300 Very Unhealthy `#8F3F97`
  - 301–500 Hazardous `#7E0023`
  - above 500 still Hazardous
- `category(aqi)` returns the band.
- `AirReading(source, time, parameter, aqi, concentration, site)`, where `parameter` is `overall`, `PM2.5`, `PM10` or `OZONE`.
- `parse_open_meteo(payload)` and `parse_airnow(payload)`. AirNow's local `dateObserved`/`hourObserved` plus `localTimeZone` are converted to UTC.
- `current(readings, now)` prefers AirNow (observed) when its newest reading is at most 2 h old, otherwise the Open-Meteo model hour. AirNow's overall AQI is the maximum over its pollutants, and `dominant` names that pollutant.

**Store:** `air_quality` (migration `0006`), primary key `(source, time, parameter)`, plus `aqi`, `concentration` and `site`. Kept forever (about 170 rows a day).

**Collector**
- `open-meteo-air` runs every 1 h (fresh for 3 h).
- `airnow` runs every 1 h (fresh for 3 h). Without `AIRNOW_API_KEY` it is not registered at all, so it never appears as stale.
- `Settings.airnow_api_key` is read from SSM `/local-weather/prod/AIRNOW_API_KEY` in prod and `.env` locally.

**API** (owner-only): `GET /api/v1/air-quality` returns:
- `current`: `{aqi, category, color, kind ('observed' or 'modelled'), source, time, dominant, site}`
- `pollutants`: the latest AirNow row per pollutant
- `hourly`: the next 24 Open-Meteo hours with their categories

**Read model:** `air.json` (schema 1) has the same shape.

**Docs:** `api-endpoints.md`, `collector.md`, `providers.md` (both providers, plus a note on the retired AirNow service) and `observation-store.md`.

## Problem Statement & Context
Late-summer wildfire smoke is the main air-quality risk on Whidbey. PurpleAir sensors nearby are a future option (paid API points).

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0015`](../../user_stories/accepted/us-0015-ingest-air-quality-and-wildfire-smoke-indicators.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through `collect()`, `GET /api/v1/air-quality` and the published read models, with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD and property tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: AQI maps to the EPA category
  Given an Open-Meteo fixture with US AQI 151
  When the owner calls `GET /api/v1/air-quality`
  Then the category is `Unhealthy` with colour `#FF0000`
```

```gherkin
Scenario: AirNow is optional
  Given no AirNow key configured
  When the collector runs
  Then only Open-Meteo is collected, the run succeeds, and freshness lists no `airnow` source
```

```gherkin
Scenario: An observed AirNow reading wins over the model
  Given an AirNow key and the recorded AirNow fixture observed within the last hour
  When the owner calls `GET /api/v1/air-quality`
  Then `current.kind` is `observed`, `current.aqi` is the highest pollutant AQI, and `dominant` names that pollutant
```

```gherkin
Scenario: The AirNow key never leaves the request
  Given an AirNow key
  When the collector runs and archives the payloads
  Then neither the archived batch nor the log output contains the key
```

## Mutation Testing Scope
- Target module: `src/observations/aqi.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- For any integer AQI ≥ 0, exactly one category applies, and categories never decrease as AQI increases.
- `current` returns an AirNow reading exactly when one is at most 2 h old, and its AQI is the maximum over that hour's pollutants.

## Scope & Architectural Invariants
- Target bounded context: `observations`, with the adapters in `providers` and the sources in `ingestion`.
- estimated_lines: 360.
- Touched source files stay strictly under 500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **Open-Meteo air quality** (CAMS) returns `us_aqi`, `pm2_5` and `pm10` hourly for the town point with no key, under the same non-commercial limits as forecasts.
- **AirNow:** AirNow observations update hourly. AirNow asks callers to cache and not loop over areas. A key exhausted within an hour returns nothing until the next hour; one client library reports 500 requests an hour per key. One call an hour is well inside that.
- **Owner decision (2026-12-25): include AirNow.** It is free; the key is registered by the owner at docs.airnowapi.org (agreeing to the EPA AirNow Data Use Guidelines) and stored as SSM SecureString `/local-weather/prod/AIRNOW_API_KEY`. Without the key the task still ships with Open-Meteo alone.
- **Open-Meteo air quality** (verified 2026-12-25): the request at 48.09,-122.58 snaps to the CAMS cell at 48.10,-122.60, and `past_days=1&forecast_days=2` returns 72 hours. A sample hour gave `us_aqi` 29, `pm2_5` 7.2 and `pm10` 7.3.
- **AirNow replacement** (verified 2026-12-25): `aq/observation/current/ziplatlong/` answered `200` with three rows:
  - PM2.5 at Port Townsend–San Juan
  - OZONE at Anacortes
  - PM10 at Everett

  All three read `Good`. The response does not echo the key.

## Completion Evidence (2026-12-25)

Merged and deployed in #41 (migration `0006`). Open-Meteo air quality wrote 216 hourly rows at the town point; AirNow wrote 3 readings. AirNow moved to `/aq/observation/current/ziplatlong/` during refinement. The key lives only in SSM `/local-weather/prod/AIRNOW_API_KEY` and is redacted in archived URLs (`API_KEY=<redacted>`, checked in the prod archive) and in error reasons. httpx/httpcore loggers stay at WARNING so request lines never log it. `air.json` showed AQI 31 Good (observed, OZONE at Anacortes). Fixed during the build: future-stamped AirNow rows no longer hide recent ones. The planned `quality` column was dropped: AirNow's QC is the reporting area and the category, already stored. Mutation: `observations.aqi` 97%.
