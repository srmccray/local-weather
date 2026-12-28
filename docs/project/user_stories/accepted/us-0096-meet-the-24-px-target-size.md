---
id: '0096'
title: "Meet the 24 px target size"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-96"
governing_prd: "PRD-0015"
scenarios:
  - "Every control is big enough to tap"
---

# US-0096 — Meet the 24 px target size

## Governing PRD
- [`PRD-0015: Front-End UX Review Against Peer Apps`](../../product/accepted/prd-0015-frontend-ux-review-against-peer-apps.md)

## User Story

**As** Wren,
**I want** to tap any control without hitting its neighbour,
**So that** the everyday questions are answered at a glance (SPIKE-0094).

## Acceptance Criteria

```gherkin
Scenario: Every control is big enough to tap
  Given the dashboard on a phone
  When Wren looks for interactive controls
  Then every button and non-inline link is at least 24 by 24 CSS px, or has 24 px of clear space
```
