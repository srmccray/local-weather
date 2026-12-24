---
id: '0015'
title: "Ingest air quality and wildfire smoke indicators"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "observations"
feature: "FEAT-OBSE-15"
governing_prd: "PRD-0004"
scenarios:
  - "AQI maps to the EPA category"
  - "AirNow is optional"
---

# US-0015 — Ingest air quality and wildfire smoke indicators

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** ingest air quality and wildfire smoke indicators,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: AQI maps to the EPA category
  Given an Open-Meteo fixture with US AQI 151
  When a client calls `GET /api/v1/air-quality`
  Then the category is `Unhealthy` with colour `#FF0000`

Scenario: AirNow is optional
  Given no AirNow key configured
  When the collector runs
  Then only Open-Meteo is collected and the run succeeds
```
