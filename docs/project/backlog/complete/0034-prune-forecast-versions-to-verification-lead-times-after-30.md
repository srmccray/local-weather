---
id: 'TASK-0034'
title: "Prune forecast versions to verification lead times after 30 days"
status: Complete
prs: ["#32", "#34"]
created: 2026-12-24
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 220
dependencies:
  - TASK-0012
  - TASK-0049
governing_adrs:
  - ADR-0018
  - ADR-0024
  - ADR-0023
governing_prds:
  - PRD-0004
governing_stories:
  - US-0034
mutation_scope:
  - src/forecasts/retention.py
---

# TASK-0034: Prune forecast versions to verification lead times after 30 days

## Summary
**`src/forecasts/retention.py`** (pure) decides which `forecast_hours` rows to keep.
- A row is kept if its vintage is 30 days old or younger, measured from `issued_at`.
- An older row is kept only if its lead time is a verification lead. The lead time is `valid_at - issued_at`, rounded to the hour. The verification leads are 6, 12, 24, 48, 72, 120 and 168 h.
- A vintage left with no hours is removed. Vintage rows themselves never change, because the store is append-only for anything inside the window.

**Store:** `ForecastStore.prune(now)` applies the decision with one set-based `DELETE … WHERE vintage issued_at < now - 30d AND lead NOT IN (…)`, and returns the counts. It runs on Postgres and SQLite.

**Job:** `prune` is registered in `composition.jobs` and run daily at 11:15 UTC (03:15 local) by a second `createScheduledInvocation` in WeatherStack (payload `{"job":"prune"}`, schedule enabled). It runs in its own invocation, so its database wake is once a day.

**API:** owner-only `GET /api/v1/admin/storage` returns:
- the row count of each table
- the forecast rows inside and outside the window
- `pg_total_relation_size` per table on Postgres, or `null` on SQLite

**Docs:** `docs/reference/observation-store.md` (retention) and `hosting.md` (the second schedule).

## Problem Statement & Context
Unpruned vintages would grow to about 1.5 GB a year, past Neon's free 0.5 GB within months. Pruned, they are about 60 MB a year. Full history stays recoverable from the S3 raw archive (TASK-0032), so pruning only drops what can be replayed.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0034`](../../user_stories/accepted/us-0034-prune-forecast-versions-to-verification-lead-times.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the `prune` job entry point, the store and the admin route, plus CDK assertions for the schedule (ADR-0003).
2. All unit, BDD, property and CDK tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Old vintages are compacted to verification leads
  Given 45 days of hourly NWS vintages with 168 hours each
  When the prune job runs
  Then vintages older than 30 days keep only rows at the 7 verification lead times
```

```gherkin
Scenario: Recent vintages are untouched
  Given vintages from the last 30 days
  When the prune job runs
  Then their row count is unchanged
```

```gherkin
Scenario: Pruning twice changes nothing
  Given the prune job has run
  When it runs again at the same time
  Then it deletes 0 rows
```

```gherkin
Scenario: The owner sees storage use
  Given a signed-in owner
  When `GET /api/v1/admin/storage` is called
  Then it lists row counts per table and the forecast rows inside and outside the window, and an anonymous call answers 401
```

## Mutation Testing Scope
- Target module: `src/forecasts/retention.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Pruning is idempotent and never removes a row inside the 30-day window, for generated vintage sets.
- Every kept old row's lead time is in the verification set.

## Scope & Architectural Invariants
- Target bounded context: `forecasts`, plus the job registration and the WeatherStack schedule.
- estimated_lines: 220.
- Touched source files stay strictly under 500 lines (ADR-0002).

## Completion Evidence (2026-12-25)

Shipped in #32 (deploy run 51836515398), plus the clock fix #34. The deploy skipped Alembic, because platform-ci only watched `alembic/**` and this repo's migrations live in `src/observations/migrations`. A manual `workflow_dispatch` (run 51837286399) applied 0002 and 0003, and platform-ci v0.4.0 (TASK-0034) adds the `migrations-dir` input that prevents a repeat.

- **Schedule:** `local-weather-prune` runs `cron(15 11 * * ? *)` UTC and is enabled with the collect flag.
- **Tests:** 4 BDD scenarios through the `prune` job and `GET /api/v1/admin/storage`: compaction to the 7 leads, recent vintages untouched, a second run deletes nothing, and the anonymous call answers `401`. There are also idempotence and window properties. #34 fixed the scenario's clock bracketing.
- **Mutation:** `forecasts/retention.py` killed 23 of 23 mutants (100%).
- **Design note:** a pure decision plus a batched delete replaces the planned single SQL `DELETE`. Rounding the lead time in SQL differs between Postgres and SQLite.
