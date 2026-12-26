---
id: '0050'
title: "Prefer modelled history over a partial observed day"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "almanac"
feature: "FEAT-ALMA-50"
governing_prd: "PRD-0007"
scenarios:
  - "A partial observed day yields to ERA5"
  - "A partial day is shown only as a last resort"
  - "A full observed day still wins"
  - "Today still compares so far"
---

# US-0050 — Prefer modelled history over a partial observed day

## Governing PRD
- [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)

## User Story

**As** Wren,
**I want** to prefer modelled history over a partial observed day,
**So that** a calendar day is only called observed when we saw most of it.

## Acceptance Criteria

```gherkin
Scenario: A partial observed day yields to ERA5
  Given an ERA5 day and an nws-observed rollup of 8 hours for the same local day
  When the owner calls `GET /api/v1/history/days`
  Then the day's temperature comes from ERA5 labelled modelled


Scenario: A partial day is shown only as a last resort
  Given an nws-observed rollup of 8 hours and no other record for that day
  When the history read model is published
  Then the day's temperature source is labelled partial with 8 hours


Scenario: A full observed day still wins
  Given an ERA5 day and an nws-observed rollup of 23 hours for the spring DST day
  When the owner calls `GET /api/v1/history/days`
  Then the day's temperature comes from nws-observed


Scenario: Today still compares so far
  Given today's rollup covers 6 hours
  When climate.json is published
  Then observed carries the rollup with hours 6 and the departures are computed from it
```
