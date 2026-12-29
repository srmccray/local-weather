---
id: '0119'
title: "See the chosen forecast"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORE-119"
governing_prd: "PRD-0019"
scenarios:
  - "The 48 hours draws the chosen temperatures"
---

# US-0119 — See the chosen forecast

## Governing PRD
- [`PRD-0019: Best-Model Forecast`](../../product/accepted/prd-0019-best-model-forecast.md)

## User Story

**As** Wren,
**I want** the 48 hours and the 7 days to use the chosen source,
**So that** the choice actually changes what I see.

## Acceptance Criteria

```gherkin
Scenario: The 48 hours draws the chosen temperatures
  Given ECMWF is selected for temperature with a bias of +0.5 °C
  When the read models are published
  Then each hour of the 48 hours is ECMWF minus 0.5 °C, or NWS where ECMWF has no value
  And NWS values are kept beside them
```
