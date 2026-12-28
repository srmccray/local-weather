---
id: '0082'
title: "See the growing season so far"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "almanac"
feature: "FEAT-ALMANAC-82"
governing_prd: "PRD-0012"
scenarios:
  - "Degree days match a hand calculation"
---

# US-0082 — See the growing season so far

## Governing PRD
- [`PRD-0012: Garden and Outdoor Planning`](../../product/accepted/prd-0012-garden-and-outdoor-planning.md)

## User Story

**As** Wren,
**I want** growing degree days since January 1 and chill hours since November 1, against normal where one exists,
**So that** I can tell whether the season is running early or late.

## Acceptance Criteria

```gherkin
Scenario: Degree days match a hand calculation
  Given a recorded year of daily history and the 1991-2020 normals
  When garden.json is published
  Then growing degree days to date match a hand calculation within 1 degree day
  And the normal to date uses the same modified base-50°F method
```
