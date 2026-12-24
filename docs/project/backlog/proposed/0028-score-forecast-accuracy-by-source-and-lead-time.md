---
id: 'TASK-0028'
title: "Score forecast accuracy by source and lead time"
status: Proposed
created: 2026-12-24
target_bc: analytics
target_release: M7
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - TASK-0012
  - TASK-0025
governing_adrs:
  - ADR-0023
  - ADR-0014
governing_prds:
  - PRD-0008
governing_stories:
  - US-0028
mutation_scope:
  - src/analytics/verification.py
---

# TASK-0028: Score forecast accuracy by source and lead time

## Summary
Join forecast vintages to observed outcomes and report MAE/bias for temperature and Brier score for rain by source (NWS, HRRR, GFS, ECMWF) and lead time; render a `Who forecasts my house best?` card.

## Problem Statement & Context
Governing PRD-0008 is an Idea: shape and accept it before refining this task.

- Governing PRD: [`PRD-0008: Forecast Verification`](../../product/idea/prd-0008-forecast-verification.md)
- Governing story: [`US-0028`](../../user_stories/accepted/us-0028-score-forecast-accuracy-by-source-and-lead-time.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Bias is computed per lead time
  Given 24-hour-lead forecasts that were 2 degF too warm on average
  When the scorecard is computed
  Then bias for that source at 24 h is +2.0 degF

Scenario: Sources with too few samples are hidden
  Given a source with 5 verified forecasts
  When the card renders
  Then that source shows `not enough data yet`
```

## Mutation Testing Scope
- Target module: `src/analytics/verification.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- MAE is non-negative and zero only when forecasts equal observations.

## Scope & Architectural Invariants
- Target Bounded Context: `analytics` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 380
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
