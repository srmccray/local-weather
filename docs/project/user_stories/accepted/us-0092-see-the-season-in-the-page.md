---
id: '0092'
title: "See the season in the page"
status: Accepted
created: 2026-12-28
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-92"
governing_prd: "PRD-0014"
scenarios:
  - "The Seasons backdrop follows the calendar"
---

# US-0092 — See the season in the page

## Governing PRD
- [`PRD-0014: Ambient Weather Backdrops`](../../product/accepted/prd-0014-ambient-weather-backdrops.md)

## User Story

**As** Quinn,
**I want** a backdrop whose palette follows the week of the year,
**So that** the page feels like Greenbank in this season.

## Acceptance Criteria

```gherkin
Scenario: The Seasons backdrop follows the calendar
  Given the Seasons backdrop on June 21
  Then its auras use the summer gold anchor
  And on November 5 they lie between autumn rust and winter slate
```
