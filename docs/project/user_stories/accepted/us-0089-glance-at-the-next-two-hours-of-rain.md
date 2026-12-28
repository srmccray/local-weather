---
id: '0089'
title: "Glance at the next two hours of rain"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-89"
governing_prd: "PRD-0013"
scenarios:
  - "The hero shows the next two hours"
---

# US-0089 — Glance at the next two hours of rain

## Governing PRD
- [`PRD-0013: Hyperlocal Rain Nowcast`](../../product/accepted/prd-0013-hyperlocal-rain-nowcast.md)

## User Story

**As** Wren,
**I want** a small 2-hour strip in the hero with the nowcast sentence,
**So that** the answer to “do I need a coat right now?” is the first thing I see.

## Acceptance Criteria

```gherkin
Scenario: The hero shows the next two hours
  Given nowcast.json with light rain starting in 15 minutes
  When Wren opens the dashboard
  Then the hero strip says "Light rain starting in about 15 min"
  And the strip is hidden when nowcast.json is more than 45 minutes old
```
