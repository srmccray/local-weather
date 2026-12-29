---
id: '0113'
title: "Change a setting without squinting"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-113"
governing_prd: "PRD-0018"
scenarios:
  - "No control wraps or clips"
---

# US-0113 — Change a setting without squinting

## Governing PRD
- [`PRD-0018: Profile Menu Revamp`](../../product/accepted/prd-0018-profile-menu-revamp.md)

## User Story

**As** Wren,
**I want** every choice to fit on its row, with a real preview of each backdrop,
**So that** I can change units, theme or backdrop in one glance at any text size.

## Acceptance Criteria

```gherkin
Scenario: No control wraps or clips
  Given a 320 px screen with text at 200 %
  When I open the profile menu
  Then no control overflows, clips or wraps its labels
  And each backdrop choice shows a preview of that backdrop
```
