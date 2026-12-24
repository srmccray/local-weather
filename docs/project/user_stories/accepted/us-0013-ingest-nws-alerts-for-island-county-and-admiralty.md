---
id: '0013'
title: "Ingest NWS alerts for Island County and Admiralty Inlet with history"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORE-13"
governing_prd: "PRD-0004"
scenarios:
  - "Active alerts are served in severity order"
  - "Superseded alerts leave the active list"
---

# US-0013 — Ingest NWS alerts for Island County and Admiralty Inlet with history

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** ingest NWS alerts for Island County and Admiralty Inlet with history,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: Active alerts are served in severity order
  Given fixtures with a Coastal Flood Advisory and a Special Weather Statement
  When a client calls `GET /api/v1/alerts?active=true`
  Then the advisory is listed first with its headline, onset and ends times

Scenario: Superseded alerts leave the active list
  Given an advisory later referenced by an update
  When the update is ingested
  Then only the update is active and the original is kept in history
```
