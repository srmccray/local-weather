---
id: '0044'
title: "Alarm when collection fails or a source goes stale"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "infra"
feature: "FEAT-INGE-44"
governing_prd: "PRD-0004"
scenarios:
  - "No successful run for three hours emails the owner"
  - "A single stale source raises its own alarm"
  - "A healthy hour raises nothing"
---

# US-0044 — Alarm when collection fails or a source goes stale

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** an email when collection stops or one source goes quiet,
**So that** gaps in the record are noticed in hours, not weeks.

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
