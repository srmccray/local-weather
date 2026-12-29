---
id: 'TASK-0110'
title: "Alarm on three failures in a row"
status: Complete
prs: ["#97"]
created: 2026-12-28
target_bc: ingestion
target_release: M16
slice_type: feat
persona: "Dev"
expected_lines: 220
dependencies:
  - TASK-0108
governing_adrs:
  - ADR-0033
  - ADR-0020
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0017
governing_stories:
  - US-0110
mutation_scope:
  - src/ingestion/failure_alarms.py
---

# TASK-0110: Alarm on three failures in a row

## Summary
Failure alarms (ADR-0033 §5):

- **`consecutive_failures(runs)` (pure)** counts a provider's newest ledger rows until a success.
- **`AlarmSink` port.** An SNS adapter that publishes to the monitoring topic, given by `ALARM_TOPIC_ARN`, and a fake for tests.
- **When.** After a run, any provider at exactly 3 publishes "<provider> failed 3 runs in a row (<class>, <status>)". A provider that succeeds after 3 or more publishes "<provider> recovered".
- **Infra.** `ALARM_TOPIC_ARN` in the function's environment, and `sns:Publish` on that topic only.

## Problem Statement & Context
One provider can fail for hours while the others succeed, and no alarm fires (SPIKE-0106).

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd with the fake sink:
  - Three failed runs publish one message naming the provider and class.
  - One or two failures publish nothing.
  - A fourth failure publishes nothing more.
  - The next success publishes one recovery message.
- Hypothesis on `consecutive_failures`.
- Infra test: the environment variable and the policy statement.

## Acceptance Criteria

```gherkin
Scenario: A third failure in a row raises one alarm
  Given nws-marine has failed two runs in a row
  When its third run fails with a 503
  Then one alarm names nws-marine, transient and 503
```

## Mutation Testing Scope
- `src/ingestion/failure_alarms.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- the count equals the number of failed rows before the newest success; it is 0 when the newest row succeeded; the alarm decision fires only at 3 and on the first success after 3 or more.

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion`.
- Estimated Implementation Diff: about 220 lines.
- No new dependencies (ADR-0016). No live network in tests: failures come from fake transports (ADR-0020).
- No URL, query string, coordinates or key in any stored error or log line (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0106](../complete/0106-spike-retry-policy-budgets-and-the-error-taxonomy.md) and [ADR-0033](../../adrs/accepted/adr-0033-collection-retries-catch-up-and-failure-alarms.md).

## Completion Evidence (2026-12-28)

Shipped in #97 (`feat(ingestion): alarm on three failures in a row`). Deployed by the main-branch pipeline on 2026-12-28.

- **Alarm.** `ingestion/failure_alarms.py` (pure, 20 of 20 mutants killed) sends "<provider> failed 3 runs in a row (<class>, <status>)" and later "<provider> recovered" to the monitoring SNS topic (`ALARM_TOPIC_ARN`, with publish granted). A failed send prints only the error type.
- **Tests.** pytest-bdd (`failure_alarms.feature`), Hypothesis for `consecutive_failures`, and an infra assertion for the topic grant.
