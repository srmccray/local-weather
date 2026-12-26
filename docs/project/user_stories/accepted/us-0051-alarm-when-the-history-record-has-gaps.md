---
id: '0051'
title: "Alarm when the history record has gaps"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "ingestion"
feature: "FEAT-INGE-51"
governing_prd: "PRD-0004"
scenarios:
  - "Recent days inside the ERA5 lag are pending, not overdue"
  - "A stalled top-up becomes overdue and alarms"
  - "The stack alarms on overdue history"
---

# US-0051 — Alarm when the history record has gaps

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** to alarm when the history record has gaps,
**So that** a stalled history top-up is noticed within a day instead of by chance.

## Acceptance Criteria

```gherkin
Scenario: Recent days inside the ERA5 lag are pending, not overdue
  Given ERA5 through 5 days ago and observations only today
  When the history read model is published
  Then coverage lists the gap days as missing and none as overdue


Scenario: A stalled top-up becomes overdue and alarms
  Given ERA5 through 12 days ago and no observations for those days
  When a collector run finishes
  Then coverage lists 5 overdue days and the EMF line reports HistoryOverdueDays 5


Scenario: The stack alarms on overdue history
  Given the synthesized WeatherStack
  Then HistoryGapAlarm watches the minimum of HistoryOverdueDays over 24 hours, and missing data does not breach
```
