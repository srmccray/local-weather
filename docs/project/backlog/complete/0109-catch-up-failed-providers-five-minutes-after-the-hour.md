---
id: 'TASK-0109'
title: "Catch up failed providers five minutes after the hour"
status: Complete
prs: ["#97"]
created: 2026-12-28
target_bc: ingestion
target_release: M16
slice_type: feat
persona: "Wren"
expected_lines: 160
dependencies:
  - TASK-0108
governing_adrs:
  - ADR-0033
  - ADR-0018
  - ADR-0003
governing_prds:
  - PRD-0017
governing_stories:
  - US-0109
mutation_scope:
  - src/ingestion/scheduler_policy.py
---

# TASK-0109: Catch up failed providers five minutes after the hour

## Summary
The catch-up (ADR-0033 §4):

- **`collect(..., catch_up=True)`** runs only the sources that are due and whose newest ledger row failed. The `collect` job reads `catch_up` from its payload.
- **Infra.** A second `createScheduledInvocation`, `cron(5 * * * ? *)`, with `{"job": "collect", "catch_up": true}`, enabled with the collector's schedule.
- **The summary** says `catch_up: true`, so the EMF run metric still counts a successful run.

## Problem Statement & Context
A failed provider waits a whole cadence for its next chance (SPIKE-0106).

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd:
  - After a failed :00 run, a :05 catch-up re-runs only that source.
  - A source that succeeded at :00 is skipped.
  - The next :00 run still runs the caught-up source, so the cadence is kept.
- Infra test: the stack has the :05 schedule with the catch-up payload.

## Acceptance Criteria

```gherkin
Scenario: A failed provider is caught up at five past
  Given nws-forecast failed at 16:00 and every other source succeeded
  When the catch-up runs at 16:05
  Then only nws-forecast is fetched
```

## Mutation Testing Scope
- `src/ingestion/scheduler_policy.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- a catch-up never selects a source whose newest run succeeded; a source caught up at :05 is due again at the next :00.

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion`.
- Estimated Implementation Diff: about 160 lines.
- No new dependencies (ADR-0016). No live network in tests: failures come from fake transports (ADR-0020).
- No URL, query string, coordinates or key in any stored error or log line (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0106](../complete/0106-spike-retry-policy-budgets-and-the-error-taxonomy.md) and [ADR-0033](../../adrs/accepted/adr-0033-collection-retries-catch-up-and-failure-alarms.md).

## Completion Evidence (2026-12-28)

Shipped in #97 (`feat(ingestion): catch up failed sources at five past the hour`). Deployed by the main-branch pipeline on 2026-12-28.

- **Schedule.** `collect-catch-up`, `cron(5 * * * ? *)`, with payload `{job: collect, catch_up: true}`; it is ENABLED in prod. The infra test counts 7 schedules, all enabled.
- **Tests.** Hypothesis properties for `catch_up_due`, and pytest-bdd for a catch-up run that collects only the sources whose last run failed.
