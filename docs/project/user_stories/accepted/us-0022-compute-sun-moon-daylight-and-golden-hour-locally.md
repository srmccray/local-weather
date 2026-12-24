---
id: '0022'
title: "Compute sun, moon, daylight and golden hour locally"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "almanac"
feature: "FEAT-ALMA-22"
governing_prd: "PRD-0006"
scenarios:
  - "Solstice day length is shortest"
  - "Theme follows the real sunset"
---

# US-0022 — Compute sun, moon, daylight and golden hour locally

## Governing PRD
- [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)

## User Story

**As** Wren,
**I want** compute sun, moon, daylight and golden hour locally,
**So that** tides, king-tide warnings, marine conditions, radar, sun and moon for a shoreline home.

## Acceptance Criteria

```gherkin
Scenario: Solstice day length is shortest
  Given the home location
  When the almanac is requested for each day of December
  Then December 21 or 22 has the minimum day length

Scenario: Theme follows the real sunset
  Given the local time is 10 minutes after today's sunset
  When the dashboard loads with `System` theme
  Then the night theme is applied
```
