---
id: '0127'
title: "See the wind beside the conditions"
status: Accepted
created: 2026-12-29
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-127"
governing_prd: "PRD-0021"
scenarios:
  - "The compass shares a row with the conditions"
---

# US-0127 — See the wind beside the conditions

## Governing PRD
- [`PRD-0021: Phone Polish`](../../product/accepted/prd-0021-phone-polish.md)

## User Story

**As** Wren,
**I want** the wind compass beside the condition text on my phone,
**So that** it does not take a row of its own.

## Acceptance Criteria

```gherkin
Scenario: The compass shares a row with the conditions
  Given the dashboard on a 412 px phone
  When the hero loads
  Then the wind compass sits beside the condition text, not below the temperature
  And on a desktop the hero is unchanged
```
