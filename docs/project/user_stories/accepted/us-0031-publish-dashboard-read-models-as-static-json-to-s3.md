---
id: '0031'
title: "Publish dashboard read models as static JSON to S3 behind CloudFront after each collection"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "ingestion"
feature: "FEAT-INGE-31"
governing_prd: "PRD-0004"
scenarios:
  - "Collection publishes fresh read models"
  - "Public page load does not touch the database"
---

# US-0031 — Publish dashboard read models as static JSON to S3 behind CloudFront after each collection

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** publish dashboard read models as static JSON to S3 behind CloudFront after each collection,
**So that** a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## Acceptance Criteria

```gherkin
Scenario: Collection publishes fresh read models
  Given a collector run that records a new K0S9 observation
  When the run finishes
  Then `/data/now.json` contains that observation and a `generated_at` within the last minute

Scenario: Public page load does not touch the database
  Given the dashboard is loaded anonymously
  When the page renders the hero, chart and alerts
  Then the request log shows no API call that opened a database session
```
