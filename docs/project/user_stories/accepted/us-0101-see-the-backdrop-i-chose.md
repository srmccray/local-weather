---
id: '0101'
title: "See the backdrop I chose"
status: Accepted
created: 2026-12-28
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-101"
governing_prd: "PRD-0022"
scenarios:
  - "Every backdrop can be seen"
---

# US-0101 — See the backdrop I chose

## Governing PRD
- [`PRD-0022: Backdrop Review and Enhancement`](../../product/accepted/prd-0022-backdrop-review-and-enhancement.md)

## User Story

**As** Quinn,
**I want** a backdrop I can actually see in both themes, on my phone and my desktop,
**So that** picking one changes the page as I expect.

## Acceptance Criteria

```gherkin
Scenario: Every backdrop can be seen
  Given the overcast-day fixtures in the light theme on a phone
  When I choose the Live sky backdrop
  Then at least 10 % of the screen differs visibly from Minimal
```
