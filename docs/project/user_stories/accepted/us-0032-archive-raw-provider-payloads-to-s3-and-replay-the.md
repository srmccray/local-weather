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
  - "Every provider fetch is archived"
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
Scenario: Every provider fetch is archived
  Given `ARCHIVE_URL` pointing at a local directory and the NWS fixture adapter
  When observations for `K0S9` are fetched through the archiving wrapper
  Then one gzip object exists under today's `raw/nws/` prefix and decompresses to the fetched payload

Scenario: Replay rebuilds an empty database
  Given an archive of 7 days of payloads and an empty database
  When running `scripts/replay.py --since 7d`
  Then observation counts equal those of the original database
```
