---
id: '0084'
title: "Find the next window for an outdoor job"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORECASTS-84"
governing_prd: "PRD-0012"
scenarios:
  - "Every window keeps every rule"
---

# US-0084 — Find the next window for an outdoor job

## Governing PRD
- [`PRD-0012: Garden and Outdoor Planning`](../../product/accepted/prd-0012-garden-and-outdoor-planning.md)

## User Story

**As** Wren,
**I want** the next windows that fit mowing, painting or kayaking,
**So that** I don't scan the 48-hour chart by eye.

## Acceptance Criteria

```gherkin
Scenario: Every window keeps every rule
  Given hourly forecasts, tides, daylight and marine advisories
  When the planner finds windows for each activity
  Then every hour inside every window satisfies every rule of its activity
  And no window is shorter than its activity's minimum
```
