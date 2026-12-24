---
id: '0024'
title: "Add marine conditions for Saratoga Passage and Admiralty Inlet"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORE-24"
governing_prd: "PRD-0006"
scenarios:
  - "Marine card shows the zone forecast"
  - "Small-craft advisory surfaces on the card"
---

# US-0024 — Add marine conditions for Saratoga Passage and Admiralty Inlet

## Governing PRD
- [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)

## User Story

**As** Wren,
**I want** add marine conditions for Saratoga Passage and Admiralty Inlet,
**So that** tides, king-tide warnings, marine conditions, radar, sun and moon for a shoreline home.

## Acceptance Criteria

```gherkin
Scenario: Marine card shows the zone forecast
  Given a recorded `PZZ133` forecast fixture
  When a client calls `GET /api/v1/marine`
  Then the response includes today's wind and wave text and the source zone

Scenario: Small-craft advisory surfaces on the card
  Given an active Small Craft Advisory for PZZ133
  When the marine card renders
  Then the advisory headline is shown
```
