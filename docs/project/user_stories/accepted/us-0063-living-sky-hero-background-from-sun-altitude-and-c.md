---
id: '0063'
title: "Living-sky hero background from sun altitude and conditions"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-63"
governing_prd: "PRD-0011"
scenarios:
  - "The sky follows the sun"
  - "Rain shows, then stills under reduced motion"
---

# US-0063 — Living-sky hero background from sun altitude and conditions

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to living-sky hero background from sun altitude and conditions,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: The sky follows the sun
  Given fixtures at dawn, midday, dusk and night
  When the hero renders
  Then its background stops match skyStops for each time and the hero text stays AA

Scenario: Rain shows, then stills under reduced motion
  Given it is raining now
  When the hero renders with no motion preference, then with reduce
  Then the rain layer animates in the first case and is absent in the second
```
