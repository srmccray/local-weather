---
id: '0067'
title: "A hand-drawn SVG condition icon set with day and night variants"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-67"
governing_prd: "PRD-0011"
scenarios:
  - "Every condition has an icon"
---

# US-0067 — A hand-drawn SVG condition icon set with day and night variants

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to a hand-drawn SVG condition icon set with day and night variants,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Every condition has an icon
  Given every NWS icon and WMO code in the fixtures
  When conditionIcon maps them for day and night
  Then each maps to a named icon and none falls back to unknown
```
