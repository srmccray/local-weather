---
id: 'TASK-0122'
title: "Collect the Kp forecast"
status: Complete
prs: ["#107"]
created: 2026-12-28
target_bc: ingestion
target_release: M19
slice_type: feat
persona: "Dev"
expected_lines: 260
dependencies:
  - SPIKE-0121
governing_adrs:
  - ADR-0036
  - ADR-0020
  - ADR-0033
governing_prds:
  - PRD-0020
governing_stories:
  - US-0122
mutation_scope:
  - src/providers/swpc_normalize.py
---

# TASK-0122: Collect the Kp forecast

## Summary
The Kp source (ADR-0036 §1):

- **`providers/swpc.py`.** An adapter on the retrying transport (TASK-0107) for `products/noaa-planetary-k-index-forecast.json`, with the recorded fixture from SPIKE-0121.
- **`providers/swpc_normalize.py` (pure).** Parses rows to `KpPeriod(start UTC, kp, kind, scale)`: the `time_tag` with no offset is UTC, and rows that are malformed or out of range are dropped.
- **Storage.** `almanac/kp_store.py` and migration 0016, `kp_forecast`: the start is the primary key, and each fetch upserts.
- **Schedule.** `ingestion/scheduler_policy.py` gains `swpc-kp` with a 3 h cadence. It joins the run ledger, the catch-up and the alarms (Group W).

**Docs:** the providers reference (SWPC) and the collector reference (sources table).

## Problem Statement & Context
Nothing on the site watches for aurora (PRD-0020).

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd through `collect()` in fixture mode:
  - the periods are stored
  - a second run within 3 h does not fetch
  - a 502 is retried and the run recovers
- Hypothesis for the normalizer: every kept row is UTC and on a 3-hour boundary with 0 ≤ Kp ≤ 9, and malformed rows are dropped, never raised.
- The migration upgrade/downgrade round trip.

## Acceptance Criteria

```gherkin
Scenario: The Kp forecast is stored
  Given the recorded SWPC Kp forecast
  When the collector runs and the Kp source is due
  Then each 3-hour period is stored with its Kp and kind
  And the source is not fetched again for 3 hours
```

## Mutation Testing Scope
- `src/providers/swpc_normalize.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- kept periods are UTC, 3-hour aligned, and 0 ≤ Kp ≤ 9; parsing never raises.

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion` (with `providers` and `almanac`).
- Estimated Implementation Diff: about 260 lines.
- No live network in tests (ADR-0020). No new dependencies (ADR-0016). The User-Agent is the repo URL.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0121](../complete/0121-spike-swpc-kp-the-aurora-threshold-and-the-darkness-rules.md) and [ADR-0036](../../adrs/accepted/adr-0036-aurora-watch-and-stargazing-window.md).

## Completion Evidence (2026-12-29)

- **Merged:** #107.
- **Deployed:** 2026-12-29 06:18 UTC. Prod is at migration 0016.
- **First run:** `swpc-kp` succeeded and stored 81 Kp periods (17 predicted), and no run failed in the next 2 h.
- **Tests:** mutation testing on `swpc_normalize` killed 52 of 54.
