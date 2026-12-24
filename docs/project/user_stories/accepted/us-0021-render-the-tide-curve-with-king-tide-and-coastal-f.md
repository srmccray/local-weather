---
id: '0021'
title: "Render the tide curve with king-tide and coastal-flood flags"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-21"
governing_prd: "PRD-0006"
scenarios:
  - "King tide is flagged"
  - "Now marker sits on the curve"
---

# US-0021 — Render the tide curve with king-tide and coastal-flood flags

## Governing PRD
- [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)

## User Story

**As** Wren,
**I want** render the tide curve with king-tide and coastal-flood flags,
**So that** tides, king-tide warnings, marine conditions, radar, sun and moon for a shoreline home.

## Acceptance Criteria

```gherkin
Scenario: King tide is flagged
  Given a predicted high in the top 2% of the year's highs
  When the coast card renders
  Then that high is labelled `King tide`

Scenario: Now marker sits on the curve
  Given the current time between a low and a high
  When the curve renders
  Then the marker shows the interpolated height and `rising`
```
