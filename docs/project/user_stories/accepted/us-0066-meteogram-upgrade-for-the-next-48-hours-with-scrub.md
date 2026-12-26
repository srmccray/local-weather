---
id: '0066'
title: "Meteogram upgrade for the next 48 hours, with scrubbing"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-66"
governing_prd: "PRD-0011"
scenarios:
  - "Scrub the forecast by keyboard"
  - "Night is shaded"
---

# US-0066 — Meteogram upgrade for the next 48 hours, with scrubbing

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to meteogram upgrade for the next 48 hours, with scrubbing,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Scrub the forecast by keyboard
  Given the meteogram has focus
  When the owner presses the right arrow six times
  Then the readout shows the forecast six hours ahead

Scenario: Night is shaded
  Given fixtures spanning dusk and dawn
  When the meteogram renders
  Then the shaded band runs from civil dusk to civil dawn
```
