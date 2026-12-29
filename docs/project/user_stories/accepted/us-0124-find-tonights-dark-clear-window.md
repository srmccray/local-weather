---
id: '0124'
title: "Find tonight's dark, clear window"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "almanac"
feature: "FEAT-ALMA-124"
governing_prd: "PRD-0020"
scenarios:
  - "A clear new-moon night has a window"
---

# US-0124 — Find tonight's dark, clear window

## Governing PRD
- [`PRD-0020: Aurora and Stargazing`](../../product/accepted/prd-0020-aurora-and-stargazing.md)

## User Story

**As** Wren,
**I want** the darkest clear window tonight, and whether aurora is possible,
**So that** I know if it is worth going outside.

## Acceptance Criteria

```gherkin
Scenario: A clear new-moon night has a window
  Given 10 % cloud from 23:00 to 03:00 and a new moon
  When tonight is worked out
  Then the stargazing window is 23:00 to 03:00
  And with 80 % cloud there is none
```
