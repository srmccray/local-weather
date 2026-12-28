---
id: '0081'
title: "Know whether tonight will frost"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORECASTS-81"
governing_prd: "PRD-0012"
scenarios:
  - "Frost on a clear, calm night"
---

# US-0081 — Know whether tonight will frost

## Governing PRD
- [`PRD-0012: Garden and Outdoor Planning`](../../product/accepted/prd-0012-garden-and-outdoor-planning.md)

## User Story

**As** Wren,
**I want** a plain sentence when tonight brings frost, with its level and when it starts,
**So that** I can cover the tender plants before bed, and only when it matters.

## Acceptance Criteria

```gherkin
Scenario: Frost on a clear, calm night
  Given a forecast night with a 30°F low, 10% sky cover and 1 m/s wind
  When the read models are published
  Then the summary says "Frost likely after" the first frost hour, with a light level
  And on a cloudy night with a 33°F low there is no frost clause
```
