---
id: '0023'
title: "Add an animated radar loop centred on Whidbey Island"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-23"
governing_prd: "PRD-0006"
scenarios:
  - "Radar loop plays recent frames"
  - "Radar respects reduced motion"
---

# US-0023 — Add an animated radar loop centred on Whidbey Island

## Governing PRD
- [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)

## User Story

**As** Wren,
**I want** add an animated radar loop centred on Whidbey Island,
**So that** tides, king-tide warnings, marine conditions, radar, sun and moon for a shoreline home.

## Acceptance Criteria

```gherkin
Scenario: Radar loop plays recent frames
  Given the RainViewer frame index fixture
  When the user presses play
  Then frames advance oldest to newest with their times shown

Scenario: Radar respects reduced motion
  Given the OS prefers reduced motion
  When the radar card renders
  Then the latest frame is shown paused
```
