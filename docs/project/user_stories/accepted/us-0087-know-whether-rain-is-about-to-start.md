---
id: '0087'
title: "Know whether rain is about to start"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-FORECASTS-87"
governing_prd: "PRD-0013"
scenarios:
  - "Rain starting soon at the town point"
---

# US-0087 — Know whether rain is about to start

## Governing PRD
- [`PRD-0013: Hyperlocal Rain Nowcast`](../../product/accepted/prd-0013-hyperlocal-rain-nowcast.md)

## User Story

**As** Wren,
**I want** a plain sentence about rain in the next 2 hours: when it starts, how heavy, and when it eases,
**So that** I can step out now or wait out a shower.

## Acceptance Criteria

```gherkin
Scenario: Rain starting soon at the town point
  Given a recorded-shape 15-minute forecast where rain reaches the town point at 15:15
  When the nowcast is computed at 15:00
  Then it says light rain starts at 15:15, within 10 minutes
  And on a dry forecast it says there is no rain in the next 2 hours
  And with scattered cells it says showers are possible without a start time
```
