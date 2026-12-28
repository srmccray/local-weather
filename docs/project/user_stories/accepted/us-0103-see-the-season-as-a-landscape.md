---
id: '0103'
title: "See the season as a landscape"
status: Accepted
created: 2026-12-28
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-103"
governing_prd: "PRD-0022"
scenarios:
  - "Seasons shows a landscape in the season's colour"
---

# US-0103 — See the season as a landscape

## Governing PRD
- [`PRD-0022: Backdrop Review and Enhancement`](../../product/accepted/prd-0022-backdrop-review-and-enhancement.md)

## User Story

**As** Quinn,
**I want** hills in the season's colour along the bottom of the page,
**So that** the Seasons backdrop says what time of year it is at a glance.

## Acceptance Criteria

```gherkin
Scenario: Seasons shows a landscape in the season's colour
  Given the Seasons backdrop on June 21
  When the page loads
  Then hills in the summer gold sit along the bottom of the page
```
