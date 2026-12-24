---
id: '0018'
title: "Render the next-48-hours chart with temperature, rain and wind"
status: Accepted
created: 2026-12-24
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-18"
governing_prd: "PRD-0005"
scenarios:
  - "Chart summarizes the next rain"
  - "Chart is keyboard scrubbable"
---

# US-0018 — Render the next-48-hours chart with temperature, rain and wind

## Governing PRD
- [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)

## User Story

**As** Quinn,
**I want** render the next-48-hours chart with temperature, rain and wind,
**So that** a phone-first glance at what it is like outside and what is coming in the next two days.

## Acceptance Criteria

```gherkin
Scenario: Chart summarizes the next rain
  Given a forecast with 70% probability starting at 15:00 local
  When the dashboard renders
  Then the caption reads `Rain likely after 3 PM` and the bar at 15:00 is labelled 70%

Scenario: Chart is keyboard scrubbable
  Given the chart has focus
  When the user presses the right arrow
  Then the crosshair advances one hour and the readout is announced
```
