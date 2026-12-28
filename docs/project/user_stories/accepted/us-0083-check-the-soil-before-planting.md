---
id: '0083'
title: "Check the soil before planting"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-83"
governing_prd: "PRD-0012"
scenarios:
  - "The Garden card shows the season and the soil"
---

# US-0083 — Check the soil before planting

## Governing PRD
- [`PRD-0012: Garden and Outdoor Planning`](../../product/accepted/prd-0012-garden-and-outdoor-planning.md)

## User Story

**As** Wren,
**I want** the 6 cm soil temperature now and for the coming week on a Garden card,
**So that** I can sow when the soil is warm enough, not by the calendar.

## Acceptance Criteria

```gherkin
Scenario: The Garden card shows the season and the soil
  Given garden.json with degree days, chill hours and soil temperature
  When Wren opens the dashboard
  Then the Garden card shows each number in the owner's units, with its normal where one exists
  And the card passes axe in both themes
```
