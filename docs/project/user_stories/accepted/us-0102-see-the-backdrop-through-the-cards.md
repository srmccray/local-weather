---
id: '0102'
title: "See the backdrop through the cards"
status: Accepted
created: 2026-12-28
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-102"
governing_prd: "PRD-0022"
scenarios:
  - "The backdrop shows through a card"
---

# US-0102 — See the backdrop through the cards

## Governing PRD
- [`PRD-0022: Backdrop Review and Enhancement`](../../product/accepted/prd-0022-backdrop-review-and-enhancement.md)

## User Story

**As** Quinn,
**I want** the backdrop to show softly through the cards, without hurting the text,
**So that** the page feels like one scene on a phone, where cards fill the screen.

## Acceptance Criteria

```gherkin
Scenario: The backdrop shows through a card
  Given the Tideline backdrop
  When I look at the 7-day outlook card
  Then its background is translucent and blurred
  And with reduced transparency it is opaque
```
