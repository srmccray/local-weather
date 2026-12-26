---
id: '0068'
title: "Apply the motion system: reveals, chart draw-on, number tweens and view transitions"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-68"
governing_prd: "PRD-0011"
scenarios:
  - "A refresh animates only what changed"
  - "Reduced motion turns it all off"
---

# US-0068 — Apply the motion system: reveals, chart draw-on, number tweens and view transitions

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to apply the motion system: reveals, chart draw-on, number tweens and view transitions,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: A refresh animates only what changed
  Given the dashboard is showing 47°F
  When now.json refreshes to 49°F
  Then the hero counts to 49°F and other cards do not re-animate

Scenario: Reduced motion turns it all off
  Given prefers-reduced-motion is reduce
  When the dashboard loads and the theme is switched
  Then no animations run and the switch is instant
```
