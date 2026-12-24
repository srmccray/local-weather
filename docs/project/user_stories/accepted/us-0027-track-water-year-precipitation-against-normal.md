---
id: '0027'
title: "Track water-year precipitation against normal"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "analytics"
feature: "FEAT-ANAL-27"
governing_prd: "PRD-0007"
scenarios:
  - "Water year resets on October 1"
  - "Percent of normal is reported"
---

# US-0027 — Track water-year precipitation against normal

## Governing PRD
- [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)

## User Story

**As** Wren,
**I want** track water-year precipitation against normal,
**So that** answers to `is this normal?`, `how wet is this winter?` and `when was it last this cold?`.

## Acceptance Criteria

```gherkin
Scenario: Water year resets on October 1
  Given daily rainfall through September 30 and on October 1
  When the water-year endpoint is called for October 1
  Then the cumulative total equals October 1 rainfall only

Scenario: Percent of normal is reported
  Given 12.0 in observed and 10.0 in normal to date
  When the card renders
  Then it reads `120% of normal`
```
