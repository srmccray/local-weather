---
id: '0028'
title: "Score forecast accuracy by source and lead time"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "analytics"
feature: "FEAT-ANAL-28"
governing_prd: "PRD-0008"
scenarios:
  - "Bias is computed per lead time"
  - "Sources with too few samples are hidden"
---

# US-0028 — Score forecast accuracy by source and lead time

## Governing PRD
- [`PRD-0008: Forecast Verification`](../../product/idea/prd-0008-forecast-verification.md)

## User Story

**As** Wren,
**I want** score forecast accuracy by source and lead time,
**So that** knowing which forecast source to trust for this house.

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
