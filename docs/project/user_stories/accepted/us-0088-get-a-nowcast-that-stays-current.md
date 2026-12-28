---
id: '0088'
title: "Get a nowcast that stays current"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "ingestion"
feature: "FEAT-INGESTION-88"
governing_prd: "PRD-0013"
scenarios:
  - "The nowcast refreshes every 15 minutes"
---

# US-0088 — Get a nowcast that stays current

## Governing PRD
- [`PRD-0013: Hyperlocal Rain Nowcast`](../../product/accepted/prd-0013-hyperlocal-rain-nowcast.md)

## User Story

**As** Wren,
**I want** the 2-hour nowcast refreshed every 15 minutes without waking the database,
**So that** the sentence is about the next 2 hours, not the last hour's forecast.

## Acceptance Criteria

```gherkin
Scenario: The nowcast refreshes every 15 minutes
  Given a recorded Open-Meteo 15-minute response and a published alerts.json
  When the nowcast job runs
  Then nowcast.json is published alone, with the raw payload archived
  And no database connection is opened
```
