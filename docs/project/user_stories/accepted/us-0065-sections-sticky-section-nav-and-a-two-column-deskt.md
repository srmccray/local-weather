---
id: '0065'
title: "Sections, sticky section nav and a two-column desktop grid"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-65"
governing_prd: "PRD-0011"
scenarios:
  - "Jump to a section"
  - "Desktop uses the width"
---

# US-0065 — Sections, sticky section nav and a two-column desktop grid

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to sections, sticky section nav and a two-column desktop grid,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Jump to a section
  Given the dashboard on a phone
  When the owner selects the Coast chip
  Then the Tides card is at the top, the Coast chip is current, and focus is on the Coast heading

Scenario: Desktop uses the width
  Given a 1440 px viewport
  When the dashboard renders
  Then Now and Coast cards sit in two columns and the page is under 60% of the single-column height
```
