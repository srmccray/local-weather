---
id: 'TASK-0033'
title: "Poll NWS alerts every 15 minutes without waking the database"
status: Proposed
created: 2026-12-24
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 220
dependencies:
  - TASK-0013
  - TASK-0031
governing_adrs:
  - ADR-0018
  - ADR-0024
  - ADR-0019
  - ADR-0020
governing_prds:
  - PRD-0004
governing_stories:
  - US-0033
mutation_scope:
  - src/forecasts/alert_diff.py
---

# TASK-0033: Poll NWS alerts every 15 minutes without waking the database

## Summary
A second, 15-minute schedule runs a lightweight alert poller: a plain GET to NWS (the alerts endpoint ignores conditional requests), a comparison of the active-set digest with the published `alerts.json`, and a write to Neon plus republish only when the active alert set changes.

## Problem Statement & Context
Keeps alert freshness at 15 minutes while database wakes stay near 24 per day; most polls end with `304 Not Modified` and no writes.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0033`](../../user_stories/accepted/us-0033-poll-nws-alerts-every-15-minutes-without-waking-th.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Unchanged alerts cause no database work
  Given NWS answers `304 Not Modified`
  When the poller runs
  Then no database session is opened and `alerts.json` is untouched

Scenario: A new advisory is published within one poll
  Given a new Coastal Flood Advisory appears in the NWS feed
  When the poller runs
  Then the alert is stored, `alerts.json` is republished, and the banner shows it
```

## Mutation Testing Scope
- Target module: `src/forecasts/alert_diff.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Alert-set diffing is symmetric: diff(a, b) adds exactly what diff(b, a) removes.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 220
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **No conditional GET:** `/alerts/active` returns a weak `ETag`, but `If-None-Match` still answers **200**, not 304, with `Cache-Control: max-age=5`. Change detection must be local: compute a digest of the sorted `(id, sent, messageType)` tuples, store it in `alerts.json`, and only write to Neon and republish when the digest changes.
- **Cost:** 96 small invocations a day, with no Neon wake unless alerts change. After PRD-0010, `alerts.json` sits behind the sign-in gate like the other read models.
