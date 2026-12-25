---
id: 'TASK-0011'
title: "Run the scheduled collector for nearby station observations and surface data freshness"
status: Complete
prs: ["#14", "#17"]
created: 2026-12-24
target_bc: ingestion
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0006
  - TASK-0010
  - TASK-0043
  - TASK-0032
governing_adrs:
  - ADR-0019
  - ADR-0018
  - ADR-0024
  - ADR-0020
governing_prds:
  - PRD-0004
governing_stories:
  - US-0011
mutation_scope:
  - src/ingestion/scheduler_policy.py
---

# TASK-0011: Run the scheduled collector for nearby station observations and surface data freshness

## Summary
Add an `ingestion` entry point the Lambda handles for hourly scheduler events (`{"job": "collect"}`) that collects every due source with bounded concurrency and per-provider timeouts, then writes all results to Neon in one batched transaction (one database wake per hour, ADR-0018) and records the run. Add `GET /api/v1/freshness` reporting last success per source.

## Problem Statement & Context
One schedule, many jobs: the collector decides which providers are due (observations hourly, alerts every run, tides daily, backfill never) so cadence changes need no infra change.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0011`](../../user_stories/accepted/us-0011-run-the-scheduled-collector-for-nearby-station-obs.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Due jobs run and others are skipped
  Given observations last collected 70 minutes ago and tides 2 hours ago
  When the collector handles a scheduler event
  Then observations are collected, tides are skipped, and both outcomes are in the run ledger

Scenario: One failing provider does not stop the run
  Given the NWS fake raising a timeout
  When the collector runs
  Then other providers still record success and freshness marks NWS `stale`
```

## Mutation Testing Scope
- Target module: `src/ingestion/scheduler_policy.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Due-ness: for any last-run time and cadence, a job is due iff now - last >= cadence (no drift across DST).

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **Stations:** the NWS station list for grid SEW/121,92 is ordered by distance. Collect `K0S9` (Port Townsend airport, ~20 min cadence), `KNUW` (NAS Whidbey, hourly plus specials), `KPAE` (Everett, ~5 min) and **`C1035`** (CWOP Port Townsend, 5 min). C1035 is a citizen station delivered with MADIS QC flags: keep its `qc` and prefer the airports when they disagree.
- **Late data:** at 04:5x UTC, K0S9's newest observation was 02:55 and KNUW's was 03:38. Each run therefore re-requests a trailing **3-hour window** (`/stations/{id}/observations?start=…`) and relies on the store's idempotent upsert; never use `/latest` alone.
- **User-Agent:** NWS requires one and may reject requests without it with 403. Use `local-weather (https://github.com/srmccray/local-weather)`, never a personal email, because the repo is public (ADR-0021).
- **Pacing:** the NWS rate limit is undisclosed ("generous"); stay at roughly 1 request a second per host. Back off on 429/5xx and retry after about 5 s.
- **Cadence registry** (data, not infra):

  | Source | Cadence |
  |---|---|
  | Observations | Every run |
  | NWS gridpoint forecast | Every run, skipped when `updateTime` is unchanged |
  | Open-Meteo | Every 3 h |
  | Air quality | Every run |
  | Alerts | Every run |
  | Tides | Daily after 10:00 UTC |
  | Backfill | Never scheduled |

- **Run order:** fetch every due source concurrently, each with its own timeout. Archive each raw payload as it arrives (TASK-0032 `ArchiveRecorder`). Then write everything to Neon in **one transaction** and record the run in the ledger: one wake an hour (ADR-0018, ADR-0024).
- **Turning it on:** this task registers `collect` in `composition.jobs.JOBS` and sets `collectScheduleEnabled: true` in `infra/bin/app.ts`. The `local-weather-collect` schedule is deployed DISABLED today.
- **Time budget:** the run must finish well inside the function timeout (90 s after TASK-0043), cold start included.

## Refinement (2026-12-25, Group F)
Facts checked:
- `NwsAdapter` exposes only `latest_observation(station)`. Live data for the NWS station list (SEW/121,92) shows K0S9 lagging about 2 h, KNUW hourly, KPAE every 5 min, and CWOP `C1035` every 5 min.
- `ObservationStore.record_observations(provider, records)` is already idempotent and writes one ledger row per call. `archiving(adapter, archive, "nws")` captures every 200 response as one batch.

Slice:
1. **NWS adapter:** `NwsAdapter.observations(station, start)` calls `/stations/{id}/observations?start=<iso>`, returns a list, and skips features without a timestamp.
   - Record live fixtures `observations_{K0S9,KNUW,KPAE,C1035}.json` (public station data, trimmed to about 6 h). `FixtureTransport` maps them by station.
2. **Scheduler policy:** `ingestion/scheduler_policy.py` (pure) holds `Source(name, cadence)` and `due(last_success, now, cadence) -> bool`.
   - The registry starts with `nws-observations` (cadence 1 h). Later tasks append forecast, air-quality and tides sources without touching infra.
3. **Collector:** `ingestion/collector.py` `collect(settings, clock)`:
   - Build the adapter and archive from settings, and read the last successful run per provider from the ledger.
   - For each due source, fetch every station's trailing 3 h window concurrently (`asyncio.gather`, a per-station timeout, and one station failing does not stop the others) inside `archiving(...)`.
   - Map with `observation_mapping.to_record`, then make **one** `record_observations("nws", …)` call, which is one transaction and one Neon wake.
   - Return a summary: per-source status `ok`, `partial`, `failed` or `skipped`, rows inserted and updated, and failed stations.
4. **Job:** register `collect` in `composition.jobs.JOBS` (`asyncio.run(collect(...))`), and set `collectScheduleEnabled: true` in `infra/bin/app.ts`, which updates the CDK test.
5. **Freshness:** `GET /api/v1/freshness` returns, per source, `last_success_at`, `newest_observed_at` and `status` (`fresh` while the newest observation is under 3 h old, otherwise `stale`), read from the ledger and the store.
   - It is anonymous for now, like `/observations`; PRD-0010's TASK-0039 puts it behind the owner.
6. **Docs:** a `docs/reference/collector.md` page, the endpoint table, and a runbook line for `aws lambda invoke --payload '{"job":"collect"}'`.

Tests: BDD through `lambda_handler.handler({"job": "collect"})` with fixture mode and SQLite, plus `/api/v1/freshness` through the app. Hypothesis covers due-ness. mutmut covers `scheduler_policy.py`. Expected diff is about 350 lines, plus fixtures.

## Completion Evidence (2026-12-25)

The hourly `collect` job is live, and the schedule is ENABLED. It wrote 30 observations from 4 stations in one transaction and archived one batch. `GET /api/v1/freshness` reports `fresh` in production. #17 fixed HTTP failing in a warm container after a job ran (`asyncio.run` closed the loop); a BDD regression scenario covers it. mutmut: 865 killed, 0 survived.
