---
id: 'TASK-0075'
title: "Add the owner-only series and coverage query API"
status: Complete
prs: ["#78"]
created: 2026-12-27
target_bc: composition
target_release: M10
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - SPIKE-0074
governing_adrs:
  - ADR-0028
  - ADR-0003
  - ADR-0009
  - ADR-0021
governing_prds:
  - PRD-0016
governing_stories:
  - US-0075
mutation_scope:
  - src/analytics/series.py
  - src/analytics/coverage.py
---

# TASK-0075: Add the owner-only series and coverage query API

## Summary
Two owner-only read routes over the store, the explorer's only data source (ADR-0028):

- **`GET /api/v1/series`** with `variable`, one or more `station`, `from`, `to` and `buckets` (at most 1,000).
  - The variable is from an allow-list in `analytics/series.py`: the observations' SI columns, plus the `daily_history` fields as `daily.tmax_c` and so on.
  - Each station returns M4 buckets: `t`, `min`, `max`, `mean`, `first`, `last` and `n`. When there are fewer rows than buckets it returns raw `points`.
  - The bucket width is `(to - from) / buckets`, with grouping done in SQL (`width_bucket` on epoch seconds). Python's `bucket()` is the pure reference that the property tests compare against.
  - Observation ranges are at most 400 days, and daily ranges can cover the whole record. Out-of-range requests return `422` with the limit.
- **`GET /api/v1/coverage`** with `from` and `to` (at most 31 days).
  - It returns `ingestion_runs` per provider per hour: `succeeded`, `failed` and `late` counts, plus `missed` when the provider's expected cadence (a table in `analytics/coverage.py`: hourly collect, 15-minute alerts, the daily jobs; an infra test pins it to the schedules in `infra/lib/weather-stack.ts`) wanted a run and none started.
  - A run is late when it started more than half a cadence after its slot.
- **`GET /api/v1/stations`** lists stations with their first and last observation, and the variables each has reported. The pickers use it.
- **All three** use `require_owner`, have Pydantic response models (so `web/openapi.json` regenerates), and send `Cache-Control: private, max-age=60`. They live in `composition/explorer_api.py`.

**Docs:**
- `api-endpoints.md` rows
- a new `docs/reference/data-explorer.md`, which covers the API in this task and grows with each slice

## Problem Statement & Context
The dashboard reads curated read models only. The store holds about 120,000 observation rows a year and 83,000 days of history, and it can be reached only from the AWS console (PRD-0016). A phone chart can't take a year of 6-minute points, so the server must bucket them.

## Definition of Done (Blackbox Frontdoor TDD)
- `tests/features/explorer_api.feature` runs through the FastAPI app with a signed owner session over a fixture store (ADR-0003, ADR-0020).
- `tests/test_series_properties.py` checks M4 invariants: bucket min and max equal the true extremes, n sums to the row count, first and last are the bucket's earliest and latest rows, and SQL and Python bucketing agree.
- Unsigned requests get `401`. Over-limit ranges get `422`.
- Mutation score of at least 80% on `analytics/series.py` and `analytics/coverage.py`.

## Acceptance Criteria

```gherkin
Scenario: Series are bucketed for the screen
  Given 30 days of 6-minute C1035 observations in the store
  When the owner requests temperature for C1035 over those days in 300 buckets
  Then the response has 300 buckets, each with min, max, mean, first, last and n
  And the bucket minimum and maximum equal the true extremes of the rows they cover
```

```gherkin
Scenario: A short range returns raw points
  Given 40 hourly KPAE observations
  When the owner requests them in 300 buckets
  Then the response holds the 40 points themselves
```

```gherkin
Scenario: Coverage marks failed and missed runs
  Given a fixture ledger where nws-observations failed for 3 runs and open-meteo skipped one slot
  When the owner requests coverage for that day
  Then nws-observations has 3 hours with failed counts and open-meteo has 1 missed hour
```

## Mutation Testing Scope
- `src/analytics/series.py`, `src/analytics/coverage.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- Bucketing is a partition: every row lands in exactly one bucket, and the bucket sums of n equal the row count. min ≤ first, last, mean ≤ max. Coverage counts per hour equal the ledger rows in that hour.

## Scope & Architectural Invariants
- Target Bounded Context: `composition`. Pure logic lives in `analytics` or `web/src/explore`; routes live in `composition` (ADR-0007).
- Estimated Implementation Diff: about 380 lines.
- No new dependencies. Charts are hand-made SVG (ADR-0016).
- No precise home position in any response, log or fixture (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- SPIKE-0074 (M4, bucket per pixel column). Prod sizes on 2026-12-27: C1035 about 230 rows a day; 418 runs in 3 days.

## Completion Evidence (2026-12-28)

Shipped in #78 (`feat(api): add the owner-only series, coverage and stations explorer API`).

**Prod check (2026-12-28).** I ran the explorer routes over prod data (the database, the S3 archive and the home point from SSM), signed in through the identity sandbox, and printed only statuses, counts and leak checks:
- `/stations`: 8 stations.
- `/coverage`: 10 providers.
- `/series`: KPAE had 22 raw points and C1035 had 42 over 6 h.

- **Tests.** 5 BDD scenarios through the app.
- **Mutation scores:** `analytics/series.py` 129/135 and `analytics/coverage.py` 121/136.
- **Deviation.** Bucketing runs in Python over narrow selects, not SQL `width_bucket`, so it is the same code on SQLite and Postgres.
