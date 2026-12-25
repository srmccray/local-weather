---
id: 'TASK-0014'
title: "Ingest Greenbank tide predictions and Port Townsend water levels"
status: Complete
prs: ["#41"]
created: 2026-12-24
target_bc: almanac
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 380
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
Add a NOAA CO-OPS adapter and two collector sources:
- **`coops-tides`** (daily): high/low predictions for Greenbank (`9447883`) for the next 30 days.
- **`coops-water-level`** (hourly): the last 24 h of 6-minute observed water level and predictions at Port Townsend (`9444900`), from which storm surge is computed.

Serve both to the owner at `GET /api/v1/tides?days=`, and publish `tides.json` beside the other read models.

**Provider** (`src/providers/coops.py`, raw JSON in the style of `providers/open_meteo.py`)
- `CoopsAdapter.predictions(station, begin, hours, interval)` with `interval` either `hilo` or `6`, and `water_level(station, hours)`.
- Every request carries `datum=MLLW&units=metric&time_zone=gmt&format=json&application=local-weather`. No key and no personal data are sent.
- `FixtureTransport` serves recorded responses: `hilo_9447883.json` (30 days), `predictions_9444900.json` and `water_level_9444900.json` (24 h each).

**Domain** (`src/almanac/tides.py`, pure)
- `TideEvent(time, height_m, kind)` with `kind` `high` or `low`. `parse_extremes(payload)` reads `t`/`v`/`type` with `type` `H` or `L`.
- `alternating(events)`: sorts by time, and when two neighbours have the same kind (a rare flat double tide) keeps the more extreme of the two. The result always alternates.
- `WaterLevel(time, observed_m, predicted_m)` and `surge_m = observed − predicted`. `join_levels(observed, predicted)` pairs points by timestamp and drops a point missing either side.
- `upcoming(events, now, days)`.

**Store** (`src/almanac/tide_store.py`, migration `0005`)
- `tide_extremes`: primary key `(station, time)`, plus `kind` and `height_m`. Upserting by key keeps re-fetched predictions idempotent.
- `water_levels`: primary key `(station, time)`, plus `observed_m`, `predicted_m` and `quality` (`p` preliminary or `v` verified). Rows newer than 30 days are kept at 6 minutes; older ones are thinned to the hour by the existing `prune` job.

**Collector:** `coops-tides` runs every 24 h (fresh for 36 h); `coops-water-level` runs every 1 h (fresh for 3 h). Raw payloads are archived under `raw/coops/`.

**API** (owner-only): `GET /api/v1/tides?days=1..30` (default 2) returns:
- `station`
- `extremes`: `[{time, height_m, kind}]`
- `water_level`: `{station, latest: {time, observed_m, predicted_m, surge_m}, series}`, where `series` is the last 24 h at 6 minutes

**Read model:** `tides.json` (schema 1, the shared envelope) has the same shape with `days=7`.

**Docs:** `api-endpoints.md`, `collector.md` (sources, read model), `providers.md` (CO-OPS fixtures) and `observation-store.md` (tables).

## Problem Statement & Context
CO-OPS needs no API key. Predictions are deterministic, so they are cheap to cache; observed levels compared with predictions reveal storm surge during king tides.

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0014`](../../user_stories/accepted/us-0014-ingest-greenbank-tide-predictions-and-port-townsen.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through `collect()`, `GET /api/v1/tides` and the published read models, with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD and property tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Tide extremes are served for today
  Given the recorded `9447883` prediction fixture
  When the tide sources are collected and the owner calls `GET /api/v1/tides?days=1`
  Then the response lists alternating high and low events with heights in metres relative to MLLW
```

```gherkin
Scenario: Surge is computed from observed minus predicted
  Given an observed water level 0.4 m above prediction at Port Townsend
  When the tides endpoint is called
  Then `surge_m` is 0.4 for that time
```

```gherkin
Scenario: Re-fetching predictions is idempotent
  Given the tide predictions were collected
  When the same predictions are collected again the next day
  Then no extreme is duplicated and the run reports 0 inserted
```

```gherkin
Scenario: tides.json is published with the other read models
  Given the recorded CO-OPS fixtures
  When a collector run writes rows
  Then tides.json carries the next 7 days of extremes and the latest surge
```

## Mutation Testing Scope
- Target module: `src/almanac/tides.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- For any series of extremes, `alternating` returns a time-ordered list that alternates high and low, and is a subset of its input.
- `join_levels` only pairs equal timestamps, and every `surge_m` equals `observed_m − predicted_m`.
- `upcoming(events, now, days)` returns exactly the events in `[now, now + days)`.

## Scope & Architectural Invariants
- Target bounded context: `almanac`, with the adapter in `providers` and the sources in `ingestion`.
- estimated_lines: 380.
- Touched source files stay strictly under 500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **Stations,** from the CO-OPS metadata API:
  - `9447883` "Green Bank" at 48.105,-122.570, on the east shore, with harmonic predictions; both `interval=hilo` and `interval=6` work.
  - `9444900` Port Townsend at 48.111,-122.760, with observed water level.
  - `9447952` Crescent Harbor, a backup.
- **Request:** `api/prod/datagetter?product=predictions&datum=MLLW&units=metric&time_zone=gmt&format=json&application=local-weather`. Fetch daily with `begin_date`/`range`, and confirm CO-OPS's per-request range limits at refinement.
- **CO-OPS limits** (verified 2026-12-25): `hilo` for 30 days (`range=720`) returned 115 events. `interval=6` for 31 days returned 7,441 points (283 kB), and even a year worked (3.3 MB), so the daily 30-day `hilo` fetch and the hourly 24 h fetches are far below any limit.
- **Water level:** `water_level` for Port Townsend returns 6-minute `t`/`v`/`s`/`f`/`q` with `q=p` (preliminary). The latest point lags real time by about 6 to 12 minutes.
- **Datum:** heights are metres relative to MLLW; Greenbank ranges from about −1.3 m to 4.2 m in late December.

## Completion Evidence (2026-12-25)

Merged and deployed in #41; migration `0005` ran in the deploy's migrations step. The first prod collect wrote 115 Greenbank (9447883) high/low extremes and 239 Port Townsend (9444900) water levels. `tides.json` published 27 upcoming extremes; the latest observed-minus-predicted surge was +0.274 m. CO-OPS is called only by public station id, with `application=local-weather`. Water levels older than the retention window are thinned by the prune job (`water_levels_thinned`). Mutation: `almanac.tides` 98%.
