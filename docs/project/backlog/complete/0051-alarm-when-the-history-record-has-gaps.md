---
id: 'TASK-0051'
title: "Alarm when the history record has gaps"
status: Complete
prs: ["#72"]
created: 2026-12-25
target_bc: ingestion
target_release: M7
slice_type: feat
persona: "Wren"
expected_lines: 200
dependencies:
  - TASK-0050
governing_adrs:
  - ADR-0006
  - ADR-0009
governing_prds:
  - PRD-0004
governing_stories:
  - US-0051
mutation_scope:
  - src/almanac/history_coverage.py
---

# TASK-0051: Alarm when the history record has gaps

## Summary
Make history gaps visible instead of silent. ERA5 lags about 5 days, and its daily top-up (`local-weather-history`) closes the gap that lag leaves. If that top-up stops, days go hollow and nothing says so.

- **Coverage (`src/almanac/history_coverage.py`, pure):** `coverage(days, today, lag)` returns:
  - `missing`: local days with no usable temperature record, from the history source rule (TASK-0050)
  - `overdue`: the subset older than the expected ERA5 lag (`ERA5_LAG = 7` days). These are gaps that should have closed.
  - `era5_through`: the newest ERA5 day
- **Read model:** `history.json` gains `coverage` (`missing`, `overdue`, `era5_through`). The calendar's caption says "ERA5 through Dec 18; 5 recent days pending", or "3 days missing" in the warning colour when any day is overdue.
- **Metric and alarm:** each collector run's EMF line (`run_metrics.py`) adds `HistoryOverdueDays`. A new `HistoryGapAlarm` in `WeatherStack` alarms when the run's minimum is above 0 for 24 hours, on the existing SNS topic. Missing data does not breach, because `CollectorNotRunningAlarm` already covers that.
- **Prod check:** the hollow 2026-12-19 to 2026-12-23 days must have closed as ERA5 caught up. This task's close records the `history.json` coverage as evidence.

**Docs:** `collector.md` (coverage), `hosting.md` (the alarm table), the how-to "The last year".

## Problem Statement & Context
At the TASK-0025 close, prod `history.json` had five days with no temperature at all, between ERA5's newest day (2026-12-18) and our first observations. That gap is expected and should close on its own. But the same picture would come from a broken history top-up, and today only someone looking at the calendar would notice.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0051`](../../user_stories/accepted/us-0051-alarm-when-the-history-record-has-gaps.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Recent days inside the ERA5 lag are pending, not overdue
  Given ERA5 through 5 days ago and observations only today
  When the history read model is published
  Then coverage lists the gap days as missing and none as overdue
```

```gherkin
Scenario: A stalled top-up becomes overdue and alarms
  Given ERA5 through 12 days ago and no observations for those days
  When a collector run finishes
  Then coverage lists 5 overdue days and the EMF line reports HistoryOverdueDays 5
```

```gherkin
Scenario: The stack alarms on overdue history
  Given the synthesized WeatherStack
  Then HistoryGapAlarm watches the minimum of HistoryOverdueDays over 24 hours, and missing data does not breach
```

## Mutation Testing Scope
- Target module: `src/almanac/history_coverage.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- `overdue` is a subset of `missing`, and every overdue day is older than `today - ERA5_LAG`.
- Filling any missing day removes it from both lists and changes nothing else.

## Scope & Architectural Invariants
- Target Bounded Context: `almanac` (pure coverage), `ingestion` (the metric) and `infra` (the alarm).
- Estimated Implementation Diff: about 200 lines.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- Prod, 2026-12-25: `era5` covers 1940-01-01 to 2026-12-18. The daily `local-weather-history` schedule does the ERA5 and CoCoRaHS top-up. Five days had no temperature, and two had no rain.
- The alarm follows the TASK-0044 pattern (an EMF metric with a `FunctionName` dimension, `treatMissingData: NOT_BREACHING`).

## Completion Evidence (2026-12-27)

Shipped in #72 (`feat(ingestion): alarm when the history record has gaps`), deployed at 78e1c86.

- **Prod.** `history.json` at 2026-12-28 04:33 UTC carries `coverage`: `era5_through` 2026-12-20, `missing` 2026-12-21 to 2026-12-24, `overdue` []. All four days are inside ERA5's 7-day lag.
- **Alarm.** `HistoryGapAlarm` is `OK`. The collector emits the EMF metric `HistoryOverdueDays`.
- **Tests.** `tests/test_history_coverage_bdd.py`, and property tests (today is excluded; overdue means age ≥ lag). Mutation score: 16/16 on `almanac/history_coverage.py`.
