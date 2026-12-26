---
id: '0071'
title: "Calmer freshness and severity-styled alerts"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-71"
governing_prd: "PRD-0011"
scenarios:
  - "Several alerts stack by severity"
---

# US-0071 — Calmer freshness and severity-styled alerts

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to calmer freshness and severity-styled alerts,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Several alerts stack by severity
  Given a Gale Warning and a Coastal Flood Advisory
  When the banner renders
  Then the warning is shown first in the warning style with "+1 more"
```
