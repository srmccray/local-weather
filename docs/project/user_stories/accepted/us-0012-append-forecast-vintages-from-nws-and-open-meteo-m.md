---
id: '0012'
title: "Append forecast vintages from NWS and Open-Meteo models"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORE-12"
governing_prd: "PRD-0004"
scenarios:
  - "A new NWS issuance appends a vintage"
  - "An unchanged issuance is not duplicated"
---

# US-0012 — Append forecast vintages from NWS and Open-Meteo models

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** append forecast vintages from NWS and Open-Meteo models,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: A new NWS issuance appends a vintage
  Given a stored vintage with `updateTime` T1
  When a payload with `updateTime` T2 > T1 is collected
  Then two vintages exist and `/forecast/hourly` serves T2

Scenario: An unchanged issuance is not duplicated
  Given a stored vintage with `updateTime` T1
  When the same payload is collected again
  Then still one vintage exists
```
