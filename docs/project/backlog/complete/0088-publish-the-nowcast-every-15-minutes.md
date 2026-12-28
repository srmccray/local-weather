---
id: 'TASK-0088'
title: "Publish the nowcast every 15 minutes"
status: Complete
prs: ["#84"]
created: 2026-12-27
target_bc: ingestion
target_release: M12
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0087
governing_adrs:
  - ADR-0030
  - ADR-0018
  - ADR-0020
  - ADR-0021
  - ADR-0003
governing_prds:
  - PRD-0013
governing_stories:
  - US-0088
mutation_scope: []
---

# TASK-0088: Publish the nowcast every 15 minutes

## Summary
The `nowcast` job (ADR-0030 §6):

- **The job.**
  - `ingestion/nowcast_job.py` makes one Open-Meteo request through the existing port and archives the raw payload under `raw/open-meteo-nowcast/<yyyy>/<mm>/<dd>/<started>.json.gz`.
  - It reads the active alerts from the published `alerts.json` through the sink, computes the nowcast and publishes `nowcast.json` alone. It never invalidates CloudFront.
  - It opens no database connection.
  - Its summary is `{"job": "nowcast", "status": "published" | "failed", "kind": …}`. A failed fetch publishes nothing, so the web's 45-minute staleness rule hides the strip.
- **Handler.** The Lambda handler routes `{"job": "nowcast"}`, and the CLI gains `nowcast` for a local run.
- **Infra.** A `nowcast` schedule at `rate(15 minutes)` beside the alert poller, enabled with the same flag.

**Docs:** `docs/reference/collector.md` (a "Nowcast job" section), `docs/reference/cli.md`, `docs/reference/hosting.md` (the schedule), and the `nowcast.json` shape.

## Problem Statement & Context
The hourly collector is too slow for a 2-hour nowcast, and the minutely values are not needed in Neon because the archive keeps them (SPIKE-0086). The alert poller already shows a 15-minute job that stays clear of the database.

## Definition of Done (Blackbox Frontdoor TDD)
- `tests/features/nowcast_job.feature`, through the job frontdoor, with the recorded fixture behind a fake transport and a file sink:
  - `nowcast.json` is published alone and the raw payload is archived
  - a failing fetch publishes nothing and reports `failed`
  - a dry nowcast while a Flood Watch is active names the watch
- The handler routes the job, and the CLI runs it.
- CDK: the snapshot or assertion test shows the new schedule.

## Acceptance Criteria

```gherkin
Scenario: The nowcast refreshes every 15 minutes
  Given a recorded Open-Meteo 15-minute response and a published alerts.json
  When the nowcast job runs
  Then nowcast.json is published alone, with the raw payload archived
  And no database connection is opened
```

## Mutation Testing Scope
- None: wiring only. The domain is TASK-0087.

## Hypothesis Invariant Properties
- none; the job is tested by scenario.

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion`.
- Estimated Implementation Diff: about 300 lines.
- No new dependencies (ADR-0016). Provider requests stay at the town point (ADR-0021). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0086](../complete/0086-spike-choose-the-rain-nowcast-method.md) and ADR-0030.

## Completion Evidence (2026-12-28)

Shipped in #84 (`feat(ingestion): publish the rain nowcast every 15 minutes`).

- **Prod check (2026-12-28).** `nowcast.json` republished on the 15-minute schedule.
- CloudFront showed no 15-minute invalidations from 15:00 UTC on. The only ones were the hourly collector's (:33) and the deploys', as `invalidate=False` intends.
