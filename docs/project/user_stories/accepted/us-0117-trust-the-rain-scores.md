---
id: '0117'
title: "Trust the rain scores"
status: Accepted
created: 2026-12-28
persona: "Dev"
target_bc: "analytics"
feature: "FEAT-ANAL-117"
governing_prd: "PRD-0019"
scenarios:
  - "A dry hour counts"
---

# US-0117 — Trust the rain scores

## Governing PRD
- [`PRD-0019: Best-Model Forecast`](../../product/accepted/prd-0019-best-model-forecast.md)

## User Story

**As** Dev,
**I want** dry hours counted in rain verification,
**So that** a source's rain-chance score reflects dry days as well as wet ones.

## Acceptance Criteria

```gherkin
Scenario: A dry hour counts
  Given a routine KPAE report with no precipitation group
  And a forecast of 30 % for that hour, issued 24 h before
  When the nightly verification runs
  Then that hour is scored as dry
```
