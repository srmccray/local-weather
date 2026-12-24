---
id: '0025'
title: "Roll up daily summaries and render a calendar heatmap"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "analytics"
feature: "FEAT-ANAL-25"
governing_prd: "PRD-0007"
scenarios:
  - "DST day rolls up 23 hours"
  - "Heatmap cells open the day"
---

# US-0025 — Roll up daily summaries and render a calendar heatmap

## Governing PRD
- [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)

## User Story

**As** Wren,
**I want** roll up daily summaries and render a calendar heatmap,
**So that** answers to `is this normal?`, `how wet is this winter?` and `when was it last this cold?`.

## Acceptance Criteria

```gherkin
Scenario: DST day rolls up 23 hours
  Given hourly observations across the March DST change
  When the rollup runs
  Then that local day aggregates 23 hourly samples

Scenario: Heatmap cells open the day
  Given a year of rollups
  When the user selects a cell
  Then a drawer shows that day's high, low, rain and gust
```
