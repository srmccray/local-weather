---
id: '0062'
title: "Tideline identity tokens, type scale and motion tokens"
status: Accepted
created: 2026-12-25
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-62"
governing_prd: "PRD-0011"
scenarios:
  - "Every token pair meets AA"
  - "Reduced motion is global"
---

# US-0062 — Tideline identity tokens, type scale and motion tokens

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Quinn,
**I want** to tideline identity tokens, type scale and motion tokens,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Every token pair meets AA
  Given the day and night token sets
  When the contrast test runs
  Then every declared text and surface pair is at least 4.5:1 and every large or graphic pair at least 3:1

Scenario: Reduced motion is global
  Given prefers-reduced-motion is reduce
  When the dashboard loads
  Then document.getAnimations() is empty after 1 second
```
