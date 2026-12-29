---
id: '0129'
title: "Read every card cleanly on a phone"
status: Accepted
created: 2026-12-29
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-129"
governing_prd: "PRD-0021"
scenarios:
  - "No badge or button is orphaned at 360 px"
---

# US-0129 — Read every card cleanly on a phone

## Governing PRD
- [`PRD-0021: Phone Polish`](../../product/accepted/prd-0021-phone-polish.md)

## User Story

**As** Wren,
**I want** every card to wrap cleanly at 360 px,
**So that** nothing looks broken on a small phone.

## Acceptance Criteria

```gherkin
Scenario: No badge or button is orphaned at 360 px
  Given the dashboard on a 360 px phone
  When I read the tide list and the day picker
  Then "King tide" is on the same line as its high
  And "Open" is on the same row as the date field
```
