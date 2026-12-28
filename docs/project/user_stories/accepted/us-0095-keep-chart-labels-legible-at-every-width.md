---
id: '0095'
title: "Keep chart labels legible at every width"
status: Accepted
created: 2026-12-28
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-95"
governing_prd: "PRD-0015"
scenarios:
  - "Chart labels stay readable"
---

# US-0095 — Keep chart labels legible at every width

## Governing PRD
- [`PRD-0015: Front-End UX Review Against Peer Apps`](../../product/accepted/prd-0015-frontend-ux-review-against-peer-apps.md)

## User Story

**As** Quinn,
**I want** to read the tide and 48-hour chart labels on a phone,
**So that** the everyday questions are answered at a glance (SPIKE-0094).

## Acceptance Criteria

```gherkin
Scenario: Chart labels stay readable
  Given the dashboard at 412 px and at 1280 px wide
  When Quinn reads the tide chart and the 48-hour chart
  Then every text label in both charts renders at least 11 CSS px tall
```
