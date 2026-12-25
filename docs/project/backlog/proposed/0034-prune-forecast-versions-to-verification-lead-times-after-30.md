---
id: 'TASK-0034'
title: "Prune forecast versions to verification lead times after 30 days"
status: Proposed
created: 2026-12-24
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 200
dependencies:
  - TASK-0012
governing_adrs:
  - ADR-0018
  - ADR-0024
  - ADR-0023
governing_prds:
  - PRD-0004
governing_stories:
  - US-0034
mutation_scope:
  - src/forecasts/retention.py
---

# TASK-0034: Prune forecast versions to verification lead times after 30 days

## Summary
A daily job keeps full forecast vintages for 30 days, then keeps only the lead times used for verification (6, 12, 24, 48, 72, 120 and 168 hours) per source and valid hour. Expose storage size and row counts in `GET /api/v1/admin/storage` (owner only).

## Problem Statement & Context
Unpruned vintages are about 1.5 GB a year (past Neon's free storage within months); pruned they are about 60 MB a year. Full history stays recoverable from the S3 archive (TASK-0032).

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0034`](../../user_stories/accepted/us-0034-prune-forecast-versions-to-verification-lead-times.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Old vintages are compacted to verification leads
  Given 45 days of hourly vintages for one source
  When the pruning job runs
  Then vintages older than 30 days keep only the 7 verification lead times

Scenario: Recent vintages are untouched
  Given vintages from the last 30 days
  When the pruning job runs
  Then their row count is unchanged
```

## Mutation Testing Scope
- Target module: `src/forecasts/retention.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Pruning is idempotent and never removes a row inside the 30-day window.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 200
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
