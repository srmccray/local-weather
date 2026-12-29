---
id: 'TASK-0118'
title: "Select the best source each night"
status: Complete
prs: ["#103"]
created: 2026-12-28
target_bc: analytics
target_release: M18
slice_type: feat
persona: "Wren"
expected_lines: 260
dependencies:
  - TASK-0117
governing_adrs:
  - ADR-0035
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0019
governing_stories:
  - US-0118
mutation_scope:
  - src/analytics/selection.py
---

# TASK-0118: Select the best source each night

## Summary
The selection (ADR-0035 §1–§4):

- **`analytics/selection.py` (pure).** `select(variable, cells, days_with_pairs, freshness, incumbent)` returns a `Choice` of source, model, bias and reason.
  - `best_match` is excluded.
  - Eligibility: a ranked 24 h cell, at least 14 days with pairs, and a fresh vintage covering 48 h.
  - Hysteresis: 0.2 °C MAE, or 0.01 Brier.
  - Bias: temperature only, at least 0.3 °C, capped at ±2 °C.
  - With nothing eligible, NWS, with the reason ("3 of 14 days scored").
- **Storage.** Migration 0015 adds `forecast_selection` (variable PK, source, model, bias_c, reason, chosen_at). The nightly `verify` job reads the incumbent and writes the new choice.
- **The API.** `verification.json` and `/api/v1/verification` gain `selection`, one entry per variable.

**Docs:** the verification explanation ("How the forecast source is chosen") and the read-models reference.

## Problem Statement & Context
The scores inform but change nothing (PRD-0019).

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd through the verify job:
  - Fewer than 14 days keeps NWS, with the reason.
  - A challenger 0.4 °C better is selected, and one 0.1 °C better the next night is not.
  - `best_match` is never chosen.
  - A stale challenger is ineligible.
  - Rain chance is chosen by Brier.
- Hypothesis: the choice is always an eligible candidate or NWS. An incumbent changes only by the margin. The bias is 0 or between 0.3 and 2 °C in magnitude, with the cell's sign.
- The migration upgrade/downgrade round-trip.

## Acceptance Criteria

```gherkin
Scenario: A better source takes over
  Given 14 days of scores where ECMWF beats NWS on temperature by 0.4 °C
  When the nightly verification runs
  Then ECMWF is selected for temperature
  And a challenger 0.1 °C better the next night does not replace it
```

## Mutation Testing Scope
- `src/analytics/selection.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- the choice is eligible or NWS; hysteresis holds; the bias bounds hold.

## Scope & Architectural Invariants
- Target Bounded Context: `analytics`.
- Estimated Implementation Diff: about 260 lines.
- No new dependencies (ADR-0016).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0116](../complete/0116-spike-choose-a-forecast-source-per-variable-from-the-scores.md) and [ADR-0035](../../adrs/accepted/adr-0035-best-model-forecast-selection.md).

## Completion Evidence (2026-12-29)

- **Merged:** #103 (829b786). Prod is at migration 0015 (`forecast_selection`).
- **Selection:** it is written by the nightly verify job at 11:30 UTC. Until its first run the read models fall back to NWS and say "not chosen yet", as ADR-0035 designs.
- **Tests:** a selection BDD of 5 scenarios and Hypothesis. #106 keyed one scenario on the day after it failed in odd UTC hours.
