---
id: '0076'
title: "Open the Data page from the profile menu"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-76"
governing_prd: "PRD-0016"
scenarios:
  - "The Data page loads on demand"
---

# US-0076 — Open the Data page from the profile menu

## Governing PRD
- [`PRD-0016: Data Explorer`](../../product/accepted/prd-0016-data-explorer.md)

## User Story

**As** Wren,
**I want** a Data page I can reach from the profile menu, with the view held in the URL,
**So that** I can bookmark or share a view with myself, and the dashboard stays as fast as it is.

## Acceptance Criteria

```gherkin
Scenario: The Data page loads on demand
  Given the signed-in dashboard
  When Wren chooses "Data" in the profile menu
  Then the address is /#/explore and the explorer chunk loads
  And the dashboard's entry bundle contains no explorer code
```
