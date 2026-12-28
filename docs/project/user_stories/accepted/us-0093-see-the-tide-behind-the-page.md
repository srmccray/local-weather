---
id: '0093'
title: "See the tide behind the page"
status: Accepted
created: 2026-12-28
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-93"
governing_prd: "PRD-0014"
scenarios:
  - "The Tideline backdrop follows the tide"
---

# US-0093 — See the tide behind the page

## Governing PRD
- [`PRD-0014: Ambient Weather Backdrops`](../../product/accepted/prd-0014-ambient-weather-backdrops.md)

## User Story

**As** Quinn,
**I want** slow waves along the bottom of the page whose height follows the tide,
**So that** the page rises and falls with the water outside.

## Acceptance Criteria

```gherkin
Scenario: The Tideline backdrop follows the tide
  Given the Tideline backdrop and tides.json with a high at 3.2 m and a low at 0.4 m
  When the predicted height is the high
  Then the wave baseline is at the top of its range
  And at the low it is at the bottom
```
