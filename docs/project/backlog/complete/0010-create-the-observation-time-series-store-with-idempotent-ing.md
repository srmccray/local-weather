---
id: 'TASK-0010'
title: "Create the observation time-series store with idempotent ingest and a run ledger"
status: Complete
prs:
  - '5'
created: 2026-12-24
target_bc: observations
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 350
dependencies:
  - TASK-0001
  - TASK-0009
governing_adrs:
  - ADR-0018
  - ADR-0022
  - ADR-0023
governing_prds:
  - PRD-0004
governing_stories:
  - US-0010
mutation_scope:
  - src/observations/aggregate.py
---

# TASK-0010: Create the observation time-series store with idempotent ingest and a run ledger

## Summary
Add Alembic migrations and a pure `Observation` aggregate keyed by `(source, station, observed_at)`, an idempotent `record_observations()` upsert, and an `ingestion_runs` ledger (provider, started/finished, rows, status, error). Expose `GET /api/v1/observations?station=&since=`.

## Problem Statement & Context
Schema follows ADR-0018 (accepted). Repositories sit behind a port, so SPIKE-0002's measurements (and a DSQL fallback, if triggered) change only the adapter, not this task. Includes a `--seed-week` option for `dev.py up --offline` using NWS fixtures. Re-running a collection must never duplicate rows; corrected provider values (NWS QC updates) overwrite in place with a revision count.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0010`](../../user_stories/accepted/us-0010-create-the-observation-time-series-store-with-idem.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Re-ingesting the same payload is idempotent
  Given observations already recorded from a fixture
  When the same payload is ingested again
  Then the row count is unchanged and the run ledger records `0 inserted, 0 updated`

Scenario: Corrected values update in place
  Given a recorded observation
  When a payload for the same key arrives with a different QC'd temperature
  Then one row remains with the new value and `revision = 2`
```

## Mutation Testing Scope
- Target module: `src/observations/aggregate.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- For any sequence of payload batches, ingest order does not change the final stored set (commutative upsert).

## Scope & Architectural Invariants
- Target Bounded Context: `observations` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Group C, PR #5, commit `6ec79da`. The observation store does commutative, idempotent ingest (revision and touched handling) with an ingestion run ledger, Alembic migrations and `GET /api/v1/observations`.
