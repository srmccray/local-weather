---
id: '0057'
title: "Score temperature forecasts by source and lead time"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "analytics"
feature: "FEAT-ANAL-57"
governing_prd: "PRD-0008"
scenarios:
  - "MAE and bias per source and lead"
  - "Thin cells are pending, not ranked"
  - "Pruned vintages still score"
---

# US-0057 — Score temperature forecasts by source and lead time

## Governing PRD
- [`PRD-0008: Forecast Verification`](../../product/accepted/prd-0008-forecast-verification.md)

## User Story

**As** Wren,
**I want** to score temperature forecasts by source and lead time,
**So that** I can see which forecast source is most accurate for this house's temperature.

## Acceptance Criteria

```gherkin
Scenario: MAE and bias per source and lead
  Given recorded vintages from NWS and two Open-Meteo models and the hourly observations they verify against
  When the verify job runs
  Then verification.json has MAE and bias at 24, 48 and 72 h for each source and model, matching hand-computed values


Scenario: Thin cells are pending, not ranked
  Given a model with 10 matched hours at 72 h
  When the verify job runs
  Then that cell is pending with n 10 and is not ranked


Scenario: Pruned vintages still score
  Given vintages older than 30 days pruned to verification leads
  When the verify job runs over 90 days
  Then their 24, 48 and 72 h hours are scored
```
