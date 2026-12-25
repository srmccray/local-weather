---
id: 'TASK-0044'
title: "Alarm when collection fails or a source goes stale"
status: Proposed
created: 2026-12-25
target_bc: infra
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 180
dependencies:
  - TASK-0011
governing_adrs:
  - ADR-0018
governing_prds:
  - PRD-0004
governing_stories:
  - US-0044
mutation_scope:
  - src/ingestion/run_metrics.py
---

# TASK-0044: Alarm when collection fails or a source goes stale

## Summary
At the end of each run, the collector emits CloudWatch Embedded Metric Format lines, which cost nothing extra to ingest beyond the log line:
- `CollectorRun{status}`
- `SourceAgeSeconds{source}`: the age of the newest stored record per source
- `RowsWritten`

`WeatherStack` adds alarms to the existing `ApiMonitoring` SNS topic:
- No `CollectorRun{status=ok}` datapoint for 3 hours, with missing data treated as breaching.
- Any `SourceAgeSeconds` above its threshold: observations 3 h, NWS forecast 6 h, Open-Meteo 9 h, tides 36 h, air quality 6 h.

## Problem Statement & Context
The canary watches `/healthz` and the API, but a broken scheduled job serves stale data with every health check green.

Upstream NWS observations arrive late, with K0S9's newest report about 2 hours old when checked on 2026-12-25, so the observation threshold must allow for that lag. If `ApiMonitoring` cannot accept extra alarms, add the hook upstream in platform-cdk first (ADR-0017).

- Governing PRD: [`PRD-0004`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0044`](../../user_stories/accepted/us-0044-alarm-when-collection-fails-or-a-source-goes-stale.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: No successful run for three hours emails the owner
  Given the synthesized stack
  When the alarms are inspected
  Then a `CollectorRun` alarm with a 3-hour window and `TreatMissingData: breaching` targets the monitoring topic
```

```gherkin
Scenario: A single stale source raises its own alarm
  Given a collector run where the tides fake has been failing for 40 hours
  When the run's metric lines are read from the captured log
  Then `SourceAgeSeconds` for `coops` exceeds its 36-hour threshold while the other sources are below theirs
```

```gherkin
Scenario: A healthy hour raises nothing
  Given a collector run where every fake succeeds
  When the metric lines are read
  Then `CollectorRun` is `ok` and every `SourceAgeSeconds` is under its threshold
```

## Mutation Testing Scope
- Target module: `src/ingestion/run_metrics.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- For any set of source ages, the emitted EMF document is valid JSON with one metric per source and the `_aws` metadata CloudWatch requires.

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 180
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- The owner must have confirmed the SNS email subscription (pending since TASK-0006).
