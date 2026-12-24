---
id: '0014'
title: "Ingest Greenbank tide predictions and Port Townsend water levels"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "almanac"
feature: "FEAT-ALMA-14"
governing_prd: "PRD-0006"
scenarios:
  - "Tide extremes are served for today"
  - "Surge is computed from observed minus predicted"
---

# US-0014 — Ingest Greenbank tide predictions and Port Townsend water levels

## Governing PRD
- [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)

## User Story

**As** Wren,
**I want** ingest Greenbank tide predictions and Port Townsend water levels,
**So that** tides, king-tide warnings, marine conditions, radar, sun and moon for a shoreline home.

## Acceptance Criteria

```gherkin
Scenario: Tide extremes are served for today
  Given the recorded `9447883` prediction fixture
  When a client calls `GET /api/v1/tides?days=1`
  Then the response lists alternating high and low events with heights in metres relative to MLLW

Scenario: Surge is computed from observed minus predicted
  Given an observed water level 0.4 m above prediction at Port Townsend
  When the tides endpoint is called
  Then `surge_m` is 0.4 for that time
```
