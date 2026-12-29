---
id: '0120'
title: "Know where the forecast comes from"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-120"
governing_prd: "PRD-0019"
scenarios:
  - "The card says which source is in use"
---

# US-0120 — Know where the forecast comes from

## Governing PRD
- [`PRD-0019: Best-Model Forecast`](../../product/accepted/prd-0019-best-model-forecast.md)

## User Story

**As** Wren,
**I want** to see which source each variable comes from and why, and to switch back to NWS,
**So that** I can trust or override the choice.

## Acceptance Criteria

```gherkin
Scenario: The card says which source is in use
  Given ECMWF is selected for temperature
  When I open the 48 hours
  Then it says "Temperature from ECMWF, best over the last 90 days"
  And choosing NWS in the profile menu draws the NWS temperatures
```
