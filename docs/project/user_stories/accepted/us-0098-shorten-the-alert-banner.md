---
id: '0098'
title: "Shorten the alert banner"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-98"
governing_prd: "PRD-0015"
scenarios:
  - "The banner names the alert once"
---

# US-0098 — Shorten the alert banner

## Governing PRD
- [`PRD-0015: Front-End UX Review Against Peer Apps`](../../product/accepted/prd-0015-frontend-ux-review-against-peer-apps.md)

## User Story

**As** Wren,
**I want** to read an alert's name and end time once, without repetition,
**So that** the everyday questions are answered at a glance (SPIKE-0094).

## Acceptance Criteria

```gherkin
Scenario: The banner names the alert once
  Given a Coastal Flood Advisory ending at 2 PM tomorrow
  When Wren reads the banner
  Then it reads the event once with "until 2 PM tomorrow"
  And the NWS headline's repeated event name and issuing office are not shown
```
