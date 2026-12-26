---
id: '0058'
title: "Score rain forecasts with a Brier score"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "analytics"
feature: "FEAT-ANAL-58"
governing_prd: "PRD-0008"
scenarios:
  - "Brier score per source and lead"
  - "A dry spell is pending, not perfect"
---

# US-0058 — Score rain forecasts with a Brier score

## Governing PRD
- [`PRD-0008: Forecast Verification`](../../product/accepted/prd-0008-forecast-verification.md)

## User Story

**As** Wren,
**I want** to score rain forecasts with a Brier score,
**So that** I can see whose rain chances to trust.

## Acceptance Criteria

```gherkin
Scenario: Brier score per source and lead
  Given recorded PoP vintages and the hourly precipitation they verify against
  When the verify job runs
  Then verification.json has Brier score and skill at 24, 48 and 72 h, matching hand-computed values


Scenario: A dry spell is pending, not perfect
  Given 40 matched hours with no rain
  When the verify job runs
  Then the rain cells are pending because fewer than 3 hours were wet
```
