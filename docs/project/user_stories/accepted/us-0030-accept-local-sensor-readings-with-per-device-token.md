---
id: '0030'
title: "Accept local sensor readings with per-device tokens and source precedence"
status: Accepted
created: 2026-12-24
persona: "Rowan"
target_bc: "sensors"
feature: "FEAT-SENS-30"
governing_prd: "PRD-0009"
scenarios:
  - "Fresh home readings win"
  - "Bad tokens are rejected"
---

# US-0030 — Accept local sensor readings with per-device tokens and source precedence

## Governing PRD
- [`PRD-0009: Home Weather Station Ingestion`](../../product/idea/prd-0009-home-weather-station-ingestion.md)

## User Story

**As** Rowan,
**I want** accept local sensor readings with per-device tokens and source precedence,
**So that** plugging in a home station and seeing its readings preferred over public stations.

## Acceptance Criteria

```gherkin
Scenario: Fresh home readings win
  Given a home reading 2 minutes old and a K0S9 reading 20 minutes old
  When `/api/v1/now` is called
  Then the hero source is `home`

Scenario: Bad tokens are rejected
  Given a request with an unknown device token
  When it posts readings
  Then the API answers `401` and stores nothing
```
