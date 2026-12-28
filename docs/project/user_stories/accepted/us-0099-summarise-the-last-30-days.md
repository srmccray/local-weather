---
id: '0099'
title: "Summarise the last 30 days"
status: Accepted
created: 2026-12-28
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-99"
governing_prd: "PRD-0015"
scenarios:
  - "The last 30 days in one line"
---

# US-0099 — Summarise the last 30 days

## Governing PRD
- [`PRD-0015: Front-End UX Review Against Peer Apps`](../../product/accepted/prd-0015-frontend-ux-review-against-peer-apps.md)

## User Story

**As** Quinn,
**I want** to see what the last 30 days were like in one line,
**So that** the everyday questions are answered at a glance (SPIKE-0094).

## Acceptance Criteria

```gherkin
Scenario: The last 30 days in one line
  Given 30 days of history with normals
  When Quinn opens Climate
  Then the history card leads with the 30-day mean temperature against normal and the rain total against normal
  And missing days are counted, not hidden
```
