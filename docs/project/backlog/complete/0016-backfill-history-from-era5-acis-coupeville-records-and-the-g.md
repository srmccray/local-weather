---
id: 'TASK-0016'
title: "Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge"
status: Complete
prs: ["#41", "#43"]
created: 2026-12-24
target_bc: ingestion
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 460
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
  - src/almanac/history.py
---

# TASK-0016: Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge

## Summary
Load the long daily history the History pages need. An operator command (`uv run python scripts/backfill.py [--source] [--until]`) and an idempotent, time-boxed Lambda job (`backfill`) both do it:

| Source | Station / cell | Range | Kind |
|---|---|---|---|
| `era5` | Open-Meteo archive, `models=era5`, at the town point | 1940-01-01 to today − 7 d | `modelled` |
| `acis-coupeville` | `COUPEVILLE 1 S` `USC00451783`, ACIS `StnData` | 1895-11-01 to 2020-08-31 (the station is closed) | `observed` |
| `cocorahs-greenbank` | `GREENBANK 0.8 W` `US1WAIS0022`, ACIS `StnData` element `pcpn` | 2011-07-01 to yesterday | `observed` |

The 1991–2020 daily normals for Coupeville come from ACIS (`normal: "91"`, one 366-day request).

**Plan** (`src/ingestion/backfill_plan.py`, pure)
- `chunks(start, end, size)` splits a date range into consecutive, non-overlapping chunks: 10 years for ERA5 daily and for ACIS.
- `remaining(source, progress, today)` resumes the day after the last completed chunk and ends at the source's own end date.

**Domain** (`src/almanac/history.py`, pure)
- `DailyRecord(source, station, date, kind, tmax_c, tmin_c, precip_mm, snow_mm, wind_max_ms, flags)`.
- `parse_era5(payload)` records the returned cell (`latitude`/`longitude`/`elevation`) as the station and treats nulls as missing.
- `parse_acis(payload, source)` converts °F to °C and inches to mm. Flags:
  - `M` is missing, and so is `S` (folded into a later accumulation)
  - `T` is trace: precipitation 0 with flag `trace`
  - an `A` suffix keeps the value with flag `accumulated`
- `parse_normals(payload)` gives one row per month and day, including Feb 29.

**Store** (`src/almanac/history_store.py`, migration `0007`)
- `daily_history`: primary key `(source, date)`. Upserts make reruns idempotent.
- `daily_normals`: primary key `(station, month, day)`.
- `backfill_progress`: primary key `source`, plus `completed_through`.

About 82,000 history rows in all, a few MB.

**Hourly ERA5** goes to the S3 archive only (ADR-0018): one gzip object per year under `raw/era5-hourly/<year>.json.gz`, never into Neon.

**Job:** the `backfill` job processes chunks until 10 minutes of the Lambda budget are spent, then returns `{"status": "partial", "next": {...}}`. Rerunning resumes. A daily `history` schedule (`cron(45 11 * * ? *)`) keeps ERA5 and CoCoRaHS current.

**API** (owner-only): `GET /api/v1/history/daily?date=` returns every source's row for that date with its `kind`, plus the Coupeville normal for the month and day.

**Docs:** `api-endpoints.md`, `collector.md` (backfill and schedule), `observation-store.md` (tables) and `providers.md` (ERA5 and ACIS fixtures).

## Problem Statement & Context
Accumulation starts today, so history makes the climate views useful from day one. ERA5 is reanalysis, not a station: label it as modelled.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0016`](../../user_stories/accepted/us-0016-backfill-history-from-era5-acis-coupeville-records.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through `scripts/backfill.py` or the `backfill` job and `GET /api/v1/history/daily`, with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD and property tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Backfill is resumable and idempotent
  Given a backfill interrupted after 1990
  When the command is rerun
  Then it resumes at 1991 and the final row counts equal an uninterrupted run
```

```gherkin
Scenario: Sources are labelled by kind
  Given a completed backfill
  When the owner queries daily history for 2020-01-01
  Then ERA5 rows are marked `modelled`, ACIS and CoCoRaHS rows `observed`, and the Coupeville normal for January 1 is included
```

```gherkin
Scenario: ACIS flags become values, not errors
  Given an ACIS day with precipitation `T` and another with `M`
  When it is backfilled
  Then the trace day stores 0 mm flagged `trace` and the missing day stores no precipitation
```

```gherkin
Scenario: Hourly ERA5 stays out of the database
  Given a completed ERA5 backfill
  When the archive is listed
  Then there is one `raw/era5-hourly/<year>.json.gz` per year and no hourly ERA5 rows in the database
```

## Mutation Testing Scope
- Target modules: `src/ingestion/backfill_plan.py` and `src/almanac/history.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Chunk planning covers any date range exactly once, with no gaps or overlaps, and no chunk exceeds the size.
- `remaining` never returns a date at or before `completed_through`.
- °F to °C and inches to mm round-trip within 0.05, and a flag never yields a negative amount.

## Scope & Architectural Invariants
- Target bounded contexts: `ingestion` (plan and job) and `almanac` (domain and store), with the adapters in `providers`.
- estimated_lines: 460.
- Touched source files stay strictly under 500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **ERA5:** `archive-api.open-meteo.com` snaps 48.09,-122.58 to a cell centred at 48.05,-122.50 (elevation 97 m), a 0.25° cell that includes water. Evaluate `models=era5_land` (0.1°) for temperature at refinement, and record which model fed each row.
- **COUPEVILLE 1 S** (`USC00451783`): ACIS reports valid dates **1895-11-01 to 2020-08-31**, so the station is no longer reporting. Records and the 1991-2020 normals are frozen; post-2020 history comes from ERA5 and CoCoRaHS.
- **CoCoRaHS `GREENBANK 0.8 W`** (`US1WAIS0022`) is served by ACIS (`StnData`, element `pcpn`) from 2011-07-01 to yesterday. No separate CoCoRaHS integration is needed.
- **ERA5 cell** (re-verified 2026-12-25): with `models=era5`, the archive snaps 48.09,-122.58 to the cell at **48.25,-122.50** (97 m), not the 48.05 noted above. `era5_land` snaps to 48.00,-122.50, starts in 1950, and returned null precipitation, so plain `era5` feeds every row.
- **ERA5 lag:** about 5 days; the last 5 days are null. The pipeline ends at today − 7 d and the daily schedule fills forward.
- **Payload size:** 10 years of ERA5 daily is about 117 kB (3,653 days); 10 years of ACIS daily is about 139 kB.
- **ACIS** returns °F and inches as strings with flags. `normal: "91"` gives the 1991–2020 daily normals for Coupeville, for example Jan 1: 43 °F / 36 °F / 0.08 in.
- **CoCoRaHS:** `US1WAIS0022` reports a valid range of 2011-07-01 to 2026-12-24.

## Completion Evidence (2026-12-25)

Merged in #41 (migration `0007`; the daily `local-weather-history` schedule is ENABLED). The Lambda run uses a 60 s budget inside the 90 s shared timeout, not the planned unbounded run. A budget-limited source ends `partial` and resumes next run; the long initial load runs from the CLI (`scripts/backfill.py`). Prod: ACIS Coupeville 45,595 days (1895-11-01 to 2020-08-31, complete); the Greenbank CoCoRaHS gauge 5,656 days through 2026-12-24; ERA5 1940-01-01 to 2026-12-18 (14,610 + 17,154 days). The first CLI run hit an Open-Meteo `429` at the 1980 hourly year. #43 makes a `429` a resumable `partial` and paces hourly ERA5 requests (`--pace`, default 6 s); the paced rerun finished with no rate limit. Mutation: `almanac.history` 93%, `ingestion.backfill_plan` 100%.
