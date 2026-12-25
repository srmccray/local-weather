---
id: 'TASK-0025'
title: "Roll up daily summaries and render a calendar heatmap"
status: Complete
prs: ["#52"]
created: 2026-12-24
target_bc: almanac
target_release: M6
slice_type: feat
persona: "Wren"
expected_lines: 440
dependencies:
  - TASK-0010
  - TASK-0016
governing_adrs:
  - ADR-0014
  - ADR-0016
  - ADR-0022
governing_prds:
  - PRD-0007
governing_stories:
  - US-0025
mutation_scope:
  - src/almanac/rollups.py
---

# TASK-0025: Roll up daily summaries and render a calendar heatmap

## Summary
Daily rollups of our own observations in the home timezone, a history read model that joins them with the backfilled record, and a year calendar heatmap on the dashboard.

**Domain (`src/almanac/rollups.py`, pure):**
- `Sample(time, temperature_c, gust_ms, wind_ms, precip_mm)` is a plain value. `ingestion` maps `StoredObservation` to it, so `almanac` keeps depending on `core` only.
- `local_days(samples, zone)` buckets reports by local date in `America/Los_Angeles`. A local day runs from local midnight to the next local midnight, so DST days are 23 or 25 hours long.
- `hourly(samples)` keeps the last report in each local clock hour, so a full day has 24 samples, a spring-forward day 23 and a fall-back day 25. (Both 01:00 hours count, keyed by UTC hour.)
- `roll_up(day, samples)` returns `Rollup(day, tmax_c, tmin_c, tmean_c, precip_mm, gust_ms, hours)`:
  - `tmax_c`/`tmin_c`: the extremes over every report of the day, so short peaks between hourly reports count.
  - `tmean_c`: the mean of the hourly samples.
  - `precip_mm`: the sum of the hourly samples' `precip_last_hour_mm`, or `None` when no sample reports precipitation.
  - `gust_ms`: the highest gust, else the highest wind.
  - `hours`: the hourly sample count.
- `degree_days(tmax_c, tmin_c)` gives heating and cooling degree days against 65 °F, from the mean of high and low (the NWS definition), in °F-days.
- `pick_station(days_by_station)` takes, for each local day, the first of K0S9, KNUW and KPAE with at least 18 hourly samples. Otherwise it takes the station with the most samples. This is the same preference as the hero's primary station (TASK-0017).

**Storage and collection:**
- Rollups are written to `daily_history` as source `nws-observed` (kind `observed`, `station` the chosen station id). The existing upsert keeps reruns idempotent.
- Migration `0010` adds nullable `tmean_c` and `hours` columns to `daily_history`. `DailyRecord` gains them as optional fields.
- After every collector run that writes observations, `collect()` rolls up local today and yesterday (reports arrive up to 2 h late) in the same database session, before the read models are published (ADR-0018). It is not a provider source, so it has no ledger row.

**Read model and API:**
- `history.json` covers the last 366 local days. For each day it gives:
  - `tmax_c`, `tmin_c`, `tmean_c`, `precip_mm`, `gust_ms`, `hdd`, `cdd`
  - the Coupeville 1991–2020 normal `normal_tmax_c`, `normal_tmin_c` and `normal_precip_mm`
  - `anomaly_c`: the mean of high and low minus the normal's
  - `sources`: which record each value came from
- The per-day choice of source:
  - **Temperature and gust:** `nws-observed`, else `era5` (labelled `modelled`).
  - **Precipitation:** `cocorahs-greenbank`, else `nws-observed`, else `era5`.
  - A day with none of them is listed with nulls.
- Owner-only `GET /api/v1/history/days?start=&end=` (at most 400 days) returns the same rows for any range.
  - The proposal's `GET /api/v1/history/daily` already exists (TASK-0016: every source for one date), so the new route is `days`.

**Web (`web/src/history/`):**
- `calendar.ts` (pure):
  - **Grid:** the year laid out as week columns, Monday first, with leading empty cells, plus month labels at least 4 weeks apart. This is the layout of movie-ranking-v2's `ActivityHeatmap`, written here.
  - **Colours:** anomaly bins (diverging, ±1/±3/±5 °C) and rain bins (sequential, by `precip_mm`). Both are token-based.
- `HistoryHeatmap.tsx`:
  - A `Temperature`/`Rain` toggle switches the colouring.
  - The grid is `role="grid"` with a roving tabindex: arrow keys move by day and week, and Home/End go to the ends. Each cell's label is its date and value.
  - Selecting a cell opens a drawer (`<dialog>`) with that day's high, low, rain, gust and degree days in the owner's units, the normal, and each value's source (`observed at K0S9`, `ERA5 (modelled)`, `CoCoRaHS Greenbank`).
  - Missing days are drawn hollow.

**Docs:** `collector.md` (the rollup step and `history.json`), `observation-store.md` (migration `0010`), `api-endpoints.md`, `web-frontend.md`, and the how-to "Use the dashboard".

## Problem Statement & Context
Local-day boundaries must follow America/Los_Angeles, including DST transition days of 23 and 25 hours.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0025`](../../user_stories/accepted/us-0025-roll-up-daily-summaries-and-render-a-calendar-heat.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: DST day rolls up 23 hours
  Given hourly observations across the March DST change
  When the rollup runs
  Then that local day aggregates 23 hourly samples
```

```gherkin
Scenario: Rollups land in the history read model
  Given a day of recorded K0S9 observations
  When a collector run writes them
  Then `history.json` has that local day from `nws-observed` with its high, low, mean, rain and gust, and the Coupeville normal
```

```gherkin
Scenario: Backfilled days fill the rest of the year
  Given ERA5 and CoCoRaHS days and no observations for them
  When the owner calls `GET /api/v1/history/days`
  Then temperatures come from ERA5 labelled modelled and rain from CoCoRaHS
```

```gherkin
Scenario: Heatmap cells open the day
  Given a year of rollups
  When the user selects a cell
  Then a drawer shows that day's high, low, rain and gust
```

## Mutation Testing Scope
- `src/almanac/rollups.py` at >=80% under Mutmut (ADR-0009).
- `web/src/history/calendar.ts` is covered by Vitest boundary tables and seeded generative checks (Mutmut covers Python only).

## Hypothesis Invariant Properties
- For any series of reports, a day's high >= mean >= low.
- The hourly sample count is the number of distinct local clock hours with a report, never more than 25.
- Bucketing never loses or duplicates a report: the days' report counts sum to the input count.
- Degree days are non-negative, and at most one of `hdd` and `cdd` is non-zero.
- (Vitest, seeded) every date in the range appears exactly once in the grid, in order, with weeks of 7 cells.

## Scope & Architectural Invariants
- Target bounded context: `almanac` (rollups and the history store), with collection in `ingestion`, the route in `composition` and the heatmap in `web`.
  - **Drift reconciled:** the proposal named a new `analytics` context. History has lived in `almanac` since TASK-0016, so these modules join it instead of starting a fourth domain context.
- estimated_lines: 440.
- Touched source files stay strictly under 500 lines (ADR-0002).
- No new dependency. The heatmap is CSS grid and buttons, with no chart library (ADR-0016).
- Page views never wake the database: the heatmap reads `history.json` (ADR-0018).


- **Coverage (prod, 2026-12-25):**
  - ERA5 at 48.25, -122.50 is daily from 1940 to 2026-12-18. The daily `local-weather-history` top-up keeps it about 5 days behind.
  - CoCoRaHS Greenbank (US1WAIS0022) is daily from 2011-07. Its rain is present on about half the days.
  - Our own observations start on 2026-12-25.
  - So, for now, almost every heatmap cell is ERA5 (modelled) or CoCoRaHS, and the labels must say so.
- **Why 18 hours:** an airport METAR station reports hourly plus specials. Fewer than 18 hours in a day means an outage, so the next station is a better record of that day.

## Completion Evidence (2026-12-25)

The first prod collect after the deploy (23:3x UTC) published `history.json` with 366 days, 2025-12-25 to 2026-12-25. The last two local days come from `nws-observed` rollups at KPAE. Dec 25 so far is 8.0/4.0 C with 0.3 mm and an anomaly of +1.83 C. Of the year's days, 359 take temperature from ERA5 (`modelled`), and rain comes from ERA5 (244 days), CoCoRaHS Greenbank (119) and `nws-observed` (1). Five days have no temperature record and render hollow. Known limitation: a partial first day (observations started 2026-12-25 UTC) still wins over ERA5 under the source rule. A follow-up could prefer ERA5 when `hours` < 18. The heatmap is a `role=grid` calendar with a roving tabindex, a Temperature/Rain toggle and a day drawer that names each value's source. Mutation: `almanac.rollups` 90%, `almanac.history_days` 93%. Deployed from #52 on 2026-12-25 (the deploy job succeeded at 15af8b1, and prod `alembic_version` is `0010`). CI passed pytest, Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
