---
id: '0072'
title: "Accessibility pass: forced colours, 200% zoom and chart data tables"
status: Accepted
created: 2026-12-25
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-72"
governing_prd: "PRD-0011"
scenarios:
  - "Forced colours keep charts readable"
  - "Reflow at 320 px"
---

# US-0072 — Accessibility pass: forced colours, 200% zoom and chart data tables

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Quinn,
**I want** to accessibility pass: forced colours, 200% zoom and chart data tables,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Forced colours keep charts readable
  Given forced-colors is active
  When the dashboard renders
  Then chart lines and axes use system colours and axe passes

Scenario: Reflow at 320 px
  Given a 320 px wide viewport at 200% text
  When the dashboard renders
  Then no card scrolls horizontally except the radar and the last-year calendar
```
