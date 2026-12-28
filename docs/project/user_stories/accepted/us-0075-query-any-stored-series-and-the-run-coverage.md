---
id: '0075'
title: "Query any stored series and the run coverage"
status: Accepted
created: 2026-12-27
persona: "Dev"
target_bc: "web"
feature: "FEAT-WEB-75"
governing_prd: "PRD-0016"
scenarios:
  - "Series are bucketed for the screen"
---

# US-0075 — Query any stored series and the run coverage

## Governing PRD
- [`PRD-0016: Data Explorer`](../../product/accepted/prd-0016-data-explorer.md)

## User Story

**As** Dev,
**I want** a bucketed series and coverage API over the store,
**So that** the Data page can chart a year of 6-minute data without sending a year of points.

## Acceptance Criteria

```gherkin
Scenario: Series are bucketed for the screen
  Given 30 days of 6-minute C1035 observations in the store
  When the owner requests temperature for C1035 over those days in 300 buckets
  Then the response has 300 buckets per station, each with min, max, mean, first, last and n
  And the bucket minimum and maximum equal the true extremes of the rows they cover
```
