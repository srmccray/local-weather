---
id: '0033'
title: "Poll NWS alerts every 15 minutes without waking the database"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORE-33"
governing_prd: "PRD-0004"
scenarios:
  - "Unchanged alerts cause no database work"
  - "A new advisory is published within one poll"
---

# US-0033 — Poll NWS alerts every 15 minutes without waking the database

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** poll NWS alerts every 15 minutes without waking the database,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: Unchanged alerts cause no database work
  Given NWS answers `304 Not Modified`
  When the poller runs
  Then no database session is opened and `alerts.json` is untouched

Scenario: A new advisory is published within one poll
  Given a new Coastal Flood Advisory appears in the NWS feed
  When the poller runs
  Then the alert is stored, `alerts.json` is republished, and the banner shows it
```
