---
id: '0078'
title: "See a year as a calendar, and the wind as a rose"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-78"
governing_prd: "PRD-0016"
scenarios:
  - "The wind rose counts calms apart"
---

# US-0078 — See a year as a calendar, and the wind as a rose

## Governing PRD
- [`PRD-0016: Data Explorer`](../../product/accepted/prd-0016-data-explorer.md)

## User Story

**As** Wren,
**I want** a calendar heatmap of daily history and a wind rose from observations,
**So that** I can see seasons, dry spells and the prevailing wind over any period.

## Acceptance Criteria

```gherkin
Scenario: The wind rose counts calms apart
  Given observations with 10 calm hours and 30 hours from the south-southwest
  When Wren opens the wind rose for that range
  Then the SSW sector holds 30 hours and the rose reports 10 calm hours separately
  And the table equivalent has the same counts
```
