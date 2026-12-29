---
id: 'TASK-0108'
title: "Classify failures in the ledger and show recovered runs"
status: Complete
prs: ["#97"]
created: 2026-12-28
target_bc: ingestion
target_release: M16
slice_type: feat
persona: "Dev"
expected_lines: 260
dependencies:
  - TASK-0107
governing_adrs:
  - ADR-0033
  - ADR-0021
  - ADR-0003
governing_prds:
  - PRD-0017
governing_stories:
  - US-0108
mutation_scope: []
---

# TASK-0108: Classify failures in the ledger and show recovered runs

## Summary
The classified ledger (ADR-0033 §3):

- **A migration.** `ingestion_runs` gains `error_class` (nullable string), `http_status` (nullable integer) and `attempts` (integer, default 1).
- **Every `record_failed_run` and `record_*_run`** takes the class, the status and the attempts.
- **The `error` text** becomes `"<ExceptionType>"` or `"<ExceptionType> <status>"`, never the message.
- **The coverage API and grid.** `/api/v1/coverage` counts `recovered` (succeeded with attempts above 1) beside the existing statuses, and the explorer's coverage grid shows it with its own label and pattern.
- **Docs.** The collector explanation and the explorer how-to.

## Problem Statement & Context
`ingestion_runs.error` holds free text with the request URL, so nothing can tell a transient 502 from a schema change (SPIKE-0106).

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd:
  - A 502-then-200 run is ledgered with attempts 2 and counted as recovered by `/api/v1/coverage`.
  - A 404 is ledgered `client` with status 404 and attempts 1.
  - No ledger `error` contains `://` or `?`.
- The migration round-trips (upgrade and downgrade).
- Vitest and Playwright: the grid shows a recovered cell with its label.

## Acceptance Criteria

```gherkin
Scenario: A run that succeeded on retry shows as recovered
  Given the NWS gridpoint answered 502 and then 200 in the last run
  When I open the coverage grid
  Then that hour shows nws-forecast as recovered
```

## Mutation Testing Scope
- None: no new domain module beyond those tested in Vitest.

## Hypothesis Invariant Properties
- none; the ledger and grid are checked through their frontdoors.

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion`.
- Estimated Implementation Diff: about 260 lines.
- No new dependencies (ADR-0016). No live network in tests: failures come from fake transports (ADR-0020).
- No URL, query string, coordinates or key in any stored error or log line (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0106](../complete/0106-spike-retry-policy-budgets-and-the-error-taxonomy.md) and [ADR-0033](../../adrs/accepted/adr-0033-collection-retries-catch-up-and-failure-alarms.md).

## Completion Evidence (2026-12-28)

Shipped in #97 (`feat(ingestion): classify failures in the ledger and show recovered runs`). Deployed by the main-branch pipeline on 2026-12-28.

- **Schema.** Migration 0014 adds `error_class`, `http_status` and `attempts` to `ingestion_runs`; prod is at revision 0014.
- **Tests.** pytest-bdd for the run ledger and the catch-up hour, and the migration round trip. Vitest and Playwright for the coverage grid's `recovered` (↻) cell: failed plus succeeded in one hour shows as recovered.
- **Errors.** Failures are recorded as `Type` or `Type status`, never the message (`describe()`).
