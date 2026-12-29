---
id: '0112'
title: "Find each setting in its group"
status: Accepted
created: 2026-12-28
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-112"
governing_prd: "PRD-0018"
scenarios:
  - "The menu reads in groups"
---

# US-0112 — Find each setting in its group

## Governing PRD
- [`PRD-0018: Profile Menu Revamp`](../../product/accepted/prd-0018-profile-menu-revamp.md)

## User Story

**As** Quinn,
**I want** the menu grouped into who I am, display settings, places to go and sign out,
**So that** I can see what each part is for at a glance.

## Acceptance Criteria

```gherkin
Scenario: The menu reads in groups
  Given I am signed in
  When I open the profile menu
  Then I see my email under "Signed in as" with the service status
  And a Display group with Units, Theme and Backdrop
  And Data explorer, then Sign out last
```
