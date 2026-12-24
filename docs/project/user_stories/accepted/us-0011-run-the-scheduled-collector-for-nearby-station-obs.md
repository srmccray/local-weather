---
id: '0011'
title: "Run the scheduled collector for nearby station observations and surface data freshness"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "ingestion"
feature: "FEAT-INGE-11"
governing_prd: "PRD-0004"
scenarios:
  - "Due jobs run and others are skipped"
  - "One failing provider does not stop the run"
---

# US-0011 — Run the scheduled collector for nearby station observations and surface data freshness

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** run the scheduled collector for nearby station observations and surface data freshness,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: Due jobs run and others are skipped
  Given observations last collected 70 minutes ago and tides 2 hours ago
  When the collector handles a scheduler event
  Then observations are collected, tides are skipped, and both outcomes are in the run ledger

Scenario: One failing provider does not stop the run
  Given the NWS fake raising a timeout
  When the collector runs
  Then other providers still record success and freshness marks NWS `stale`
```
