---
id: '0019'
title: "Render the 7-day outlook with NWS narrative and an alert banner"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-19"
governing_prd: "PRD-0005"
scenarios:
  - "Alert banner leads the page"
  - "Week range bars share one scale"
---

# US-0019 — Render the 7-day outlook with NWS narrative and an alert banner

## Governing PRD
- [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)

## User Story

**As** Wren,
**I want** render the 7-day outlook with NWS narrative and an alert banner,
**So that** a phone-first glance at what it is like outside and what is coming in the next two days.

## Acceptance Criteria

```gherkin
Scenario: Alert banner leads the page
  Given an active Coastal Flood Advisory
  When the dashboard renders
  Then a banner with the advisory headline appears above the hero and opens the full text

Scenario: Week range bars share one scale
  Given a week with lows from 34 to 41 and highs from 44 to 52
  When the outlook renders
  Then every bar is positioned on the same 34-52 degF scale
```
