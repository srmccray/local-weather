---
id: '0061'
title: "Move theme, units and service status into a profile dropdown"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-61"
governing_prd: "PRD-0011"
scenarios:
  - "Preferences live in the profile menu"
  - "The menu is keyboard and screen-reader friendly"
  - "The header is compact"
---

# US-0061 — Move theme, units and service status into a profile dropdown

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to move theme, units and service status into a profile dropdown,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Preferences live in the profile menu
  Given the owner's dashboard on a phone
  When they open the profile menu and choose Metric and Night
  Then temperatures read in °C, the night theme applies, and the header shows no unit or theme controls

Scenario: The menu is keyboard and screen-reader friendly
  Given the profile button has focus
  When the owner presses Enter, tabs through the controls and presses Escape
  Then the menu opens, every control is reachable, it closes and focus returns to the button

Scenario: The header is compact
  Given a 412×915 viewport
  When the dashboard renders
  Then the header is at most 64 px tall in day and night
```
