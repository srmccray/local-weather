---
id: '0085'
title: "See the next good day for each activity"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-85"
governing_prd: "PRD-0012"
scenarios:
  - "The outlook lists the next window per activity"
---

# US-0085 — See the next good day for each activity

## Governing PRD
- [`PRD-0012: Garden and Outdoor Planning`](../../product/accepted/prd-0012-garden-and-outdoor-planning.md)

## User Story

**As** Wren,
**I want** the next good window per activity in the outlook,
**So that** planning the week takes one glance.

## Acceptance Criteria

```gherkin
Scenario: The outlook lists the next window per activity
  Given planner.json with a painting window tomorrow and no kayaking window this week
  When Wren opens the outlook
  Then it says when the painting window starts and ends in the owner's zone
  And it says plainly that no kayaking window fits this week
```
