---
id: '0097'
title: "Say king tide tonight in the tide summary"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-97"
governing_prd: "PRD-0015"
scenarios:
  - "A king tide is said in words"
---

# US-0097 — Say king tide tonight in the tide summary

## Governing PRD
- [`PRD-0015: Front-End UX Review Against Peer Apps`](../../product/accepted/prd-0015-frontend-ux-review-against-peer-apps.md)

## User Story

**As** Wren,
**I want** to know from one sentence whether tonight brings a king tide,
**So that** the everyday questions are answered at a glance (SPIKE-0094).

## Acceptance Criteria

```gherkin
Scenario: A king tide is said in words
  Given a king high within the next 24 hours
  When Wren opens Coast
  Then the tide summary reads "King tide tonight at 12:51 AM, 10.2 ft" (or "today" and that time)
  And with no king high in the next 24 hours the summary does not mention one
```
