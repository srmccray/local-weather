---
id: 'TASK-0057'
title: "Score temperature forecasts by source and lead time"
status: Complete
prs: ["#75"]
created: 2026-12-25
target_bc: analytics
target_release: M8
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - TASK-0034
  - TASK-0050
governing_adrs:
  - ADR-0014
  - ADR-0022
  - ADR-0006
  - ADR-0009
governing_prds:
  - PRD-0008
governing_stories:
  - US-0057
mutation_scope:
  - src/analytics/verification.py
---

# TASK-0057: Score temperature forecasts by source and lead time

## Summary
This creates the `analytics` bounded context, already in the context map (ADR-0014: `analytics -> observations, forecasts, almanac`). It scores every stored temperature forecast against what happened.

**Domain (`src/analytics/verification.py`, pure):**
- `Pair(source, model, lead_h, valid_at, forecast_c, observed_c)`.
- `pairs(vintages, observations)` matches each forecast hour to the observation at the same `valid_at` hour:
  - The observation is the hourly sample (`almanac.rollups.hourly`) of that local day's chosen station (`pick_station`), the same station the history uses.
  - Lead is `lead_hours(issued_at, valid_at)` from TASK-0034, kept only for leads 24, 48 and 72.
- `score(pairs)` gives MAE, bias (mean of forecast minus observed) and `n` per `(source, model, lead)`. A cell needs `n >= 24` before it is ranked. With fewer, it is `pending` and still reports `n`.
- Sources are labelled honestly. The NWS forecast is for the town point, but the observation is an airport. The doc says "scored against KPAE/KNUW/K0S9", so the score includes the distance between the forecast point and the station, the same for every source.

**Storage and job:**
- A nightly `verify` job (a new `local-weather-verify` schedule, 03:30 local, via `createScheduledInvocation`) scores the last 90 days.
- Results go to `verification_scores` (migration `0011`: `computed_at`, `source`, `model`, `lead_h`, `metric`, `value`, `n`, `window_days`), keeping only the latest run.
- The job reads, and never writes, vintages and observations.

**Read model and API:**
- `verification.json`: `window` (`start`, `end`, `days_with_pairs`), and `temperature` rows (`source`, `model`, `lead_h`, `mae_c`, `bias_c`, `n`, `rank` or `pending`).
- `GET /api/v1/verification` serves the same shape for the owner.

**Docs:** a new reference `verification.md` (method, station matching, why 24 pairs), `collector.md` (the read model), `hosting.md` (the schedule), `api-endpoints.md`.

## Problem Statement & Context
Forecast versions have been stored since TASK-0012 and TASK-0049 (NWS, and Open-Meteo `best_match`, `gfs_hrrr`, `ecmwf_ifs025` and `gem_hrdps_continental`). Vintages older than 30 days are pruned to the verification leads {6, 12, 24, 48, 72, 120, 168} h (TASK-0034). Our own hourly observations arrive every hour. Nothing scores the forecasts yet (PRD-0008).

- Governing PRD: [`PRD-0008: Forecast Verification`](../../product/accepted/prd-0008-forecast-verification.md)
- Governing story: [`US-0057`](../../user_stories/accepted/us-0057-score-temperature-forecasts-by-source-and-lead-tim.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: MAE and bias per source and lead
  Given recorded vintages from NWS and two Open-Meteo models and the hourly observations they verify against
  When the verify job runs
  Then verification.json has MAE and bias at 24, 48 and 72 h for each source and model, matching hand-computed values
```

```gherkin
Scenario: Thin cells are pending, not ranked
  Given a model with 10 matched hours at 72 h
  When the verify job runs
  Then that cell is pending with n 10 and is not ranked
```

```gherkin
Scenario: Pruned vintages still score
  Given vintages older than 30 days pruned to verification leads
  When the verify job runs over 90 days
  Then their 24, 48 and 72 h hours are scored
```

## Mutation Testing Scope
- Target module: `src/analytics/verification.py`, at >=80% under Mutmut (ADR-0009). Tests use a non-Pacific zone so the local-day matching mutants die.

## Hypothesis Invariant Properties
- MAE >= |bias| for any set of pairs.
- Adding a constant c to every forecast shifts bias by c and leaves `n` unchanged.
- Pairs never match across different `valid_at` hours. Every pair's lead is in {24, 48, 72}.

## Scope & Architectural Invariants
- Target Bounded Context: `analytics` (new package `src/analytics`), plus the job in `ingestion` and the route in `composition`.
- Estimated Implementation Diff: about 380 lines.
- One migration (`0011`). One new schedule; no new provider calls, because it reads only stored data.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- **Data, 2026-12-25:** `forecast_vintages` and `forecast_hours` (`source`, `model`, `issued_at`; `valid_at` plus `VALUE_FIELDS`). Open-Meteo `MODELS = best_match, gfs_hrrr, ecmwf_ifs025, gem_hrdps_continental` every 3 h; NWS hourly.
- **Data volume:** observations began 2026-12-25, so the 90-day outcome in PRD-0008 is first checkable around 2027-03-25. Until then the card says how many days it has.

## Completion Evidence (2026-12-27)

Shipped in #75 (`feat(analytics): score temperature forecasts by source and lead time`).

- **Deploy.** The deploy ran migration 0011 (`verification_scores`) and added the fifth schedule (`verify`, 11:30 UTC).
- **Prod run.** Invoking `{"job":"verify"}` on 2026-12-28 returned `ok`: 43 pairs, 10 cells, all pending, published. `verification.json` scores against K0S9 with 2 days with pairs. Every temperature cell is pending until a source reaches 24 pairs at a lead; ranking is expected from about 2027-03-25.
- **Tests.**
  - 3 BDD scenarios through the Lambda handler, plus the owner route.
  - 11 property tests in Asia/Tokyo.
  - Mutation score: 152/155 on `analytics/verification.py`. The 3 survivors are equivalent mutants.
- **Deviation.** The job lives in `composition/verify_job.py`, not `ingestion`, because the bc-dag rule forbids `ingestion` importing `analytics`.
