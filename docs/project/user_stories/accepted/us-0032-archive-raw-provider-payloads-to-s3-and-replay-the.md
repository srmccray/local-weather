---
id: '0032'
title: "Archive raw provider payloads to S3 and replay them to rebuild the database"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "ingestion"
feature: "FEAT-INGE-32"
governing_prd: "PRD-0004"
scenarios:
  - "Every collection is archived"
  - "Replay rebuilds an empty database"
---

# US-0032 — Archive raw provider payloads to S3 and replay them to rebuild the database

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** archive raw provider payloads to S3 and replay them to rebuild the database,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: Every collection is archived
  Given a collector run fetching NWS and Open-Meteo
  When the run finishes
  Then one gzip object per provider exists under today's `raw/` prefix

Scenario: Replay rebuilds an empty database
  Given an archive of 7 days of payloads and an empty database
  When running `scripts/replay.py --since 7d`
  Then observation and vintage counts equal those of the original database
```
