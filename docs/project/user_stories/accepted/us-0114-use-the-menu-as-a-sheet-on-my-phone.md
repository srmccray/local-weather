---
id: '0114'
title: "Use the menu as a sheet on my phone"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-114"
governing_prd: "PRD-0018"
scenarios:
  - "The menu opens as a sheet"
---

# US-0114 — Use the menu as a sheet on my phone

## Governing PRD
- [`PRD-0018: Profile Menu Revamp`](../../product/accepted/prd-0018-profile-menu-revamp.md)

## User Story

**As** Wren,
**I want** the menu to open as a sheet over a dimmed page on my phone,
**So that** it reads as a menu and closes with a tap outside.

## Acceptance Criteria

```gherkin
Scenario: The menu opens as a sheet
  Given a 412 px phone
  When I open the profile menu
  Then it opens as a bottom sheet over a scrim
  And tapping the scrim closes it and returns focus to the avatar
```
