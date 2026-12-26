---
id: '0069'
title: "Sun-arc and moon-phase visual for the sky card"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-69"
governing_prd: "PRD-0011"
scenarios:
  - "The sun sits where it is"
---

# US-0069 — Sun-arc and moon-phase visual for the sky card

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to sun-arc and moon-phase visual for the sky card,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: The sun sits where it is
  Given fixtures at 10:00 on Dec 25
  When the sky card renders
  Then the sun marker is at the arc position for 10:00 and the label states the time to sunset
```
