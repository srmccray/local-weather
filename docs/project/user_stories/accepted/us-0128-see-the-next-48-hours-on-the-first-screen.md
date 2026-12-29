---
id: '0128'
title: "See the next 48 hours on the first screen"
status: Accepted
created: 2026-12-29
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-128"
governing_prd: "PRD-0021"
scenarios:
  - "The 48-hour headline is on the first screen"
---

# US-0128 — See the next 48 hours on the first screen

## Governing PRD
- [`PRD-0021: Phone Polish`](../../product/accepted/prd-0021-phone-polish.md)

## User Story

**As** Wren,
**I want** the 48-hour headline on my first screen,
**So that** I see when the rain starts without scrolling.

## Acceptance Criteria

```gherkin
Scenario: The 48-hour headline is on the first screen
  Given the dashboard on a 412 × 915 phone with one alert
  When it loads
  Then the 48-hour headline is fully inside the first screen
  And every hero value shown before is still shown
```
