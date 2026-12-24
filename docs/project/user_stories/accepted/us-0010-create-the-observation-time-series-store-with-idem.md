---
id: '0010'
title: "Create the observation time-series store with idempotent ingest and a run ledger"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "observations"
feature: "FEAT-OBSE-10"
governing_prd: "PRD-0004"
scenarios:
  - "Re-ingesting the same payload is idempotent"
  - "Corrected values update in place"
---

# US-0010 — Create the observation time-series store with idempotent ingest and a run ledger

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** create the observation time-series store with idempotent ingest and a run ledger,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: Re-ingesting the same payload is idempotent
  Given observations already recorded from a fixture
  When the same payload is ingested again
  Then the row count is unchanged and the run ledger records `0 inserted, 0 updated`

Scenario: Corrected values update in place
  Given a recorded observation
  When a payload for the same key arrives with a different QC'd temperature
  Then one row remains with the new value and `revision = 2`
```
