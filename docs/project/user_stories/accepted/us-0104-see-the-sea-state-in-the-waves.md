---
id: '0104'
title: "See the sea state in the waves"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-104"
governing_prd: "PRD-0022"
scenarios:
  - "Rough water raises the waves"
---

# US-0104 — See the sea state in the waves

## Governing PRD
- [`PRD-0022: Backdrop Review and Enhancement`](../../product/accepted/prd-0022-backdrop-review-and-enhancement.md)

## User Story

**As** Wren,
**I want** the Tideline waves to grow with the sea and quicken with the wind,
**So that** the backdrop hints at the water before I read the marine card.

## Acceptance Criteria

```gherkin
Scenario: Rough water raises the waves
  Given the Tideline backdrop and marine.json with a 1.8 m sea
  When the page loads
  Then the waves are taller than on a 0.1 m sea
```
