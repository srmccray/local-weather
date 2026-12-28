---
id: '0077'
title: "Chart a variable across stations, and see the gaps"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-77"
governing_prd: "PRD-0016"
scenarios:
  - "A provider failing for 3 runs shows as 3 marked cells"
---

# US-0077 — Chart a variable across stations, and see the gaps

## Governing PRD
- [`PRD-0016: Data Explorer`](../../product/accepted/prd-0016-data-explorer.md)

## User Story

**As** Wren,
**I want** small-multiple time series with a brush, and a coverage matrix of provider runs,
**So that** I can compare stations and see at a glance where a provider failed.

## Acceptance Criteria

```gherkin
Scenario: A provider failing for 3 runs shows as 3 marked cells
  Given a fixture run ledger where nws-observations failed for 3 consecutive runs
  When Wren opens the coverage view for that day
  Then the nws-observations row shows 3 cells marked failed, by colour and by glyph
  And the coverage table lists the same 3 hours as failed
```
