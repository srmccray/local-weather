---
id: '0009'
title: "Add the NWS provider adapter behind WeatherSourcePort with recorded fixtures"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "providers"
feature: "FEAT-PROV-09"
governing_prd: "PRD-0004"
scenarios:
  - "Adapter normalizes an NWS observation"
  - "Missing values stay missing"
---

# US-0009 — Add the NWS provider adapter behind WeatherSourcePort with recorded fixtures

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** add the NWS provider adapter behind WeatherSourcePort with recorded fixtures,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: Adapter normalizes an NWS observation
  Given the recorded `K0S9` latest-observation fixture
  When the fake adapter fetches the latest observation
  Then temperature is in degC, wind in m/s, the timestamp is UTC, and the source is `nws:K0S9`

Scenario: Missing values stay missing
  Given a fixture where `windGust.value` is null
  When the observation is normalized
  Then gust is `None`, never `0`
```
