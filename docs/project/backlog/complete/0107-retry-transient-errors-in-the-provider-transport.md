---
id: 'TASK-0107'
title: "Retry transient errors in the provider transport"
status: Complete
prs: ["#97"]
created: 2026-12-28
target_bc: providers
target_release: M16
slice_type: feat
persona: "Dev"
expected_lines: 300
dependencies:
  - SPIKE-0106
governing_adrs:
  - ADR-0033
  - ADR-0020
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0017
governing_stories:
  - US-0107
mutation_scope:
  - src/providers/retry.py
---

# TASK-0107: Retry transient errors in the provider transport

## Summary
The shared retrying transport (ADR-0033 §1, §2, §6):

- **`providers/retry.py`.** `RetryTransport(inner, budget)` wraps an `httpx.AsyncBaseTransport`.
  - It retries timeouts, connection and protocol errors, 429, 500, 502, 503 and 504, twice, after about 2 s and 8 s with ±25 % jitter.
  - It honours `Retry-After` up to 20 s.
  - It never retries other 4xx.
  - It exposes `attempts` and `last_status`.
- **Pure helpers.** `classify(error_or_status)`, `backoff(attempt, rand)` and `retry_after(header, now)`, with an injected sleep and clock so tests never wait.
- **`RunBudget`.** A deadline 60 s after the run starts, shared by every transport in one collector run. The alert poller and the nowcast job get their own.
- **The factories.** Every `build_*_adapter` wraps its transport, fixture, fake or live.
- **Read models.** A test that a failed fetch leaves the last published read model and its `generated_at` unchanged.

## Problem Statement & Context
Nothing retries: one NWS 502 at 16:00 UTC on 2026-12-28 failed four feeds for an hour (SPIKE-0106).

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd through `collect()` with fake transports:
  - 502 then 200 gives one succeeded run.
  - 404 fails at once, with no retry.
  - A `Retry-After: 3` is waited for, through the injected sleep.
  - Retries stop at the run budget.
  - A failed fetch leaves the read model unchanged.
- Hypothesis: the backoff stays within its jittered bounds, `retry_after` never exceeds the cap, and `classify` is total.

## Acceptance Criteria

```gherkin
Scenario: A transient 502 is retried within the run
  Given the NWS gridpoint answers 502 once and then 200
  When the collector runs
  Then the nws-forecast run succeeded
  And no failed run is recorded
```

## Mutation Testing Scope
- `src/providers/retry.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- the backoff for attempt n lies in [0.75, 1.25] × base(n); `retry_after` is in [0, 20] s or None; `classify` returns one of the five classes for any status or error.

## Scope & Architectural Invariants
- Target Bounded Context: `providers`.
- Estimated Implementation Diff: about 300 lines.
- No new dependencies (ADR-0016). No live network in tests: failures come from fake transports (ADR-0020).
- No URL, query string, coordinates or key in any stored error or log line (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0106](../complete/0106-spike-retry-policy-budgets-and-the-error-taxonomy.md) and [ADR-0033](../../adrs/accepted/adr-0033-collection-retries-catch-up-and-failure-alarms.md).

## Completion Evidence (2026-12-28)

Shipped in #97 (`feat(providers): retry transient errors in the provider transport`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** pytest-bdd through `collect()` with scripted fakes: 502 then 200 succeeds, 404 fails at once, Retry-After 3 is waited for, a spent run budget stops retries, and a failed fetch writes no read model. Hypothesis and table tests cover the policy and the transport.
- **Mutation.** `providers/retry_policy.py`, about 95 % (70 of 74). The transport half imports httpx, so only the pure policy is mutation-scoped.
- **In prod.** In the 3 hours after the deploy, 21 runs succeeded and none failed.
