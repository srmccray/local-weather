---
id: '0073'
title: "Front-end performance budget in CI"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-73"
governing_prd: "PRD-0011"
scenarios:
  - "The budget holds"
---

# US-0073 — Front-end performance budget in CI

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to front-end performance budget in CI,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: The budget holds
  Given the production build
  When the budget check runs
  Then JS and CSS are within budget and the lab LCP is under 2.0 s on throttled mobile
```
