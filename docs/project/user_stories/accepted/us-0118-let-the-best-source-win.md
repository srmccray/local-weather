---
id: '0118'
title: "Let the best source win"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "analytics"
feature: "FEAT-ANAL-118"
governing_prd: "PRD-0019"
scenarios:
  - "A better source takes over"
---

# US-0118 — Let the best source win

## Governing PRD
- [`PRD-0019: Best-Model Forecast`](../../product/accepted/prd-0019-best-model-forecast.md)

## User Story

**As** Wren,
**I want** the forecast source chosen by how well each has done here,
**So that** the numbers I plan by are the ones that have been right.

## Acceptance Criteria

```gherkin
Scenario: A better source takes over
  Given 14 days of scores where ECMWF beats NWS on temperature by 0.4 °C
  When the nightly verification runs
  Then ECMWF is selected for temperature
  And a challenger 0.1 °C better the next night does not replace it
```
