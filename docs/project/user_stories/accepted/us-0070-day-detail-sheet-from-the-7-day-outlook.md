---
id: '0070'
title: "Day detail sheet from the 7-day outlook"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-70"
governing_prd: "PRD-0011"
scenarios:
  - "Open a day"
---

# US-0070 — Day detail sheet from the 7-day outlook

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to day detail sheet from the 7-day outlook,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Open a day
  Given the 7-day outlook
  When the owner selects Saturday
  Then a sheet shows Saturday's hourly chart, narrative, sun times and tides, and Escape returns focus to Saturday
```
