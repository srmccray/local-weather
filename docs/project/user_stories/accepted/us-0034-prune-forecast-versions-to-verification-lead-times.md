---
id: '0034'
title: "Prune forecast versions to verification lead times after 30 days"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORE-34"
governing_prd: "PRD-0004"
scenarios:
  - "Old vintages are compacted to verification leads"
  - "Recent vintages are untouched"
---

# US-0034 — Prune forecast versions to verification lead times after 30 days

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** prune forecast versions to verification lead times after 30 days,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: Old vintages are compacted to verification leads
  Given 45 days of hourly vintages for one source
  When the pruning job runs
  Then vintages older than 30 days keep only the 7 verification lead times

Scenario: Recent vintages are untouched
  Given vintages from the last 30 days
  When the pruning job runs
  Then their row count is unchanged
```
