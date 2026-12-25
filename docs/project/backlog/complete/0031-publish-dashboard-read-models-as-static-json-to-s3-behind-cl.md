---
id: 'TASK-0031'
title: "Publish dashboard read models as static JSON to S3 behind CloudFront after each collection"
status: Complete
prs: ["#32"]
created: 2026-12-24
target_bc: ingestion
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 330
dependencies:
  - TASK-0011
  - TASK-0012
  - TASK-0041
  - TASK-0043
governing_adrs:
  - ADR-0018
  - ADR-0024
  - ADR-0022
  - ADR-0026
governing_prds:
  - PRD-0004
governing_stories:
  - US-0031
mutation_scope:
  - src/ingestion/read_models.py
---

# TASK-0031: Publish dashboard read models as static JSON to S3 behind CloudFront after each collection

## Summary
At the end of each collector run that wrote anything, render the read models and publish them under `data/` in the site bucket.

**Rendering** (`src/ingestion/read_models.py`, pure)
- `render(inputs, generated_at) -> dict[name, bytes]`: deterministic, compact JSON with sorted keys.
- Every document carries `schema: 1`, `generated_at`, `location` and `sources`.
  - `location` is `core.location.TOWN_POINT` (ADR-0026), never the home.
  - `sources` is the `/api/v1/freshness` entries.
- The documents:

| File | Contents |
|---|---|
| `now.json` | latest observation per station (the same fields as `ObservationOut`), plus the "primary" one. The primary is the freshest of K0S9, KNUW and KPAE that is under 90 minutes old, otherwise the freshest overall |
| `hourly.json` | past 24 h of primary-station observations, and the next 48 h from the latest NWS vintage (TASK-0012). Includes `issued_at` |
| `daily.json` | `daily_summary` for the next 7 local days from the latest NWS vintage |

- `alerts.json` moves to TASK-0013, which owns alerts.

**Publishing** (`src/ingestion/publish.py`, behind a `ReadModelSink` port)
- `S3Sink` puts each file to `s3://<site bucket>/data/<name>` with `Content-Type: application/json` and `Cache-Control: public, max-age=60, must-revalidate`, then creates one invalidation for `/data/*`.
  - Invalidations are free for the first 1,000 paths a month, and a wildcard counts as one: ~720 a month at hourly runs.
- `FileSink` writes to a directory for local dev (`.local/site/data/`). `scripts/dev.py up` serves it through Vite at `/data`.
- A run with 0 rows written publishes nothing.
- The renderer reads the store once, inside the collector's existing session (one database wake an hour, ADR-0018).

**Configuration:** `READ_MODEL_URL`, which is `s3://<bucket>/data` in prod (set by WeatherStack from the site bucket) or `file://.local/site/data`. `DISTRIBUTION_ID` is set in prod. The permissions already exist (TASK-0043).

**Deploy:** `deploy.yml` passes `static-exclude-args: --exclude "data/*"`. Otherwise the SPA sync's `--delete` would remove the read models on every deploy.

**Web:** add `web/src/api/readModels.ts`, a typed `fetchReadModel(name)` through `apiFetch`, so a `401` triggers the session-lost flow (TASK-0040). Types are hand-written from the schema. Rendering the dashboards is TASK-0017 onwards.

**Docs:** a "Read models" section in `docs/reference/collector.md`, plus `hosting.md` (cache headers, invalidation, the sync exclude).

## Problem Statement & Context
This is the biggest lever in the composite strategy. Page views never wake Neon, and the dashboard loads from the edge in one request even during a database or Lambda cold start. The read models sit behind the sign-in gate (TASK-0041), so `/data/*` is never public.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0031`](../../user_stories/accepted/us-0031-publish-dashboard-read-models-as-static-json-to-s3.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through `collect()` with a `FileSink` (or an in-memory sink at the port), the rendered files, and CDK assertions for the new environment (ADR-0003).
2. All unit, BDD, Vitest and CDK tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Collection publishes fresh read models
  Given a collector run that records a new K0S9 observation and an NWS vintage
  When the run finishes
  Then `data/now.json` contains that observation as primary, `generated_at` is the run time, `hourly.json` holds 48 forecast hours, and one `/data/*` invalidation was requested
```

```gherkin
Scenario: Read models never carry the home location
  Given precise home coordinates are configured
  When read models are rendered
  Then every document's location is 48.09, -122.58 and no precise coordinate appears in any file
```

```gherkin
Scenario: A run that wrote nothing publishes nothing
  Given every source is skipped or unchanged
  When the collector runs
  Then no file is written and no invalidation is requested
```

```gherkin
Scenario: The dashboard loads without the API
  Given a signed-in owner and published read models
  When the web app fetches `now.json` through `fetchReadModel`
  Then it gets the document with no `/api/v1/*` request, and a `401` from `/data/*` triggers the session-lost redirect
```

## Mutation Testing Scope
- Target module: `src/ingestion/read_models.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Rendering is deterministic: the same stored inputs and `generated_at` always produce byte-identical JSON.
- The choice of primary station is a function of observation ages only, and always returns a station that is present in the input.

## Scope & Architectural Invariants
- Target bounded context: `ingestion`, plus the one-line `deploy.yml` input, the WeatherStack environment, and the web fetch helper.
- estimated_lines: 330.
- Touched source files stay strictly under 500 lines (ADR-0002). `collector.py` is 149 lines, and publishing stays in `publish.py`.

## Completion Evidence (2026-12-25)

Shipped in #32 (deploy run 51836515398), plus the clock fix #34. The deploy skipped Alembic, because platform-ci only watched `alembic/**` and this repo's migrations live in `src/observations/migrations`. A manual `workflow_dispatch` (run 51837286399) applied 0002 and 0003, and platform-ci v0.4.0 (TASK-0034) adds the `migrations-dir` input that prevents a repeat.

- **Prod:** `s3://<site bucket>/data/{now,hourly,daily}.json` were written at 19:36 UTC with `application/json` and `public, max-age=60, must-revalidate`. `hourly.json` has primary `KPAE`, 48 forecast hours and location `48.09, -122.58`.
- **Edge:** `/data/now.json` with a valid `lw_site` cookie returns `200 application/json`; anonymously it returns `401`.
- **Tests:** 3 BDD scenarios (publish with one `/data/*` invalidation, the town point only, nothing published when nothing was written), deterministic-render and primary-station properties, 3 Vitest cases for `fetchReadModel`, and CDK assertions for `READ_MODEL_URL` and `DISTRIBUTION_ID`.
- **Mutation:** `ingestion/read_models.py` killed 83 of 92 mutants (90%).
- **Local dev:** `dev.py collect` writes to the git-ignored `web/public/data`, which Vite serves, instead of a custom Vite plugin. That avoided adding `@types/node`.
