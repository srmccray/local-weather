---
id: '0091'
title: "Choose a backdrop that stays chosen"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-91"
governing_prd: "PRD-0014"
scenarios:
  - "Choose a backdrop"
---

# US-0091 — Choose a backdrop that stays chosen

## Governing PRD
- [`PRD-0014: Ambient Weather Backdrops`](../../product/accepted/prd-0014-ambient-weather-backdrops.md)

## User Story

**As** Wren,
**I want** a choice of page backdrop in the profile menu, from Live sky to none, kept on this device,
**So that** the page has the mood I want, and none when I want calm.

## Acceptance Criteria

```gherkin
Scenario: Choose a backdrop
  Given a first visit to the dashboard
  Then the Minimal backdrop is shown
  When Wren picks Live sky in the profile menu and reloads
  Then the Live sky backdrop is shown
  And under reduced motion document.getAnimations() is empty
```
