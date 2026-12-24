---
id: '0016'
title: "Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "ingestion"
feature: "FEAT-INGE-16"
governing_prd: "PRD-0007"
scenarios:
  - "Backfill is resumable and idempotent"
  - "Sources are labelled by kind"
---

# US-0016 — Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge

## Governing PRD
- [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)

## User Story

**As** Wren,
**I want** backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge,
**So that** answers to `is this normal?`, `how wet is this winter?` and `when was it last this cold?`.

## Acceptance Criteria

```gherkin
Scenario: Backfill is resumable and idempotent
  Given a backfill interrupted after 1990
  When the command is rerun
  Then it resumes at 1991 and the final row counts equal an uninterrupted run

Scenario: Sources are labelled by kind
  Given a completed backfill
  When querying daily history for 2020-01-01
  Then ERA5 rows are marked `modelled`, ACIS and CoCoRaHS rows `observed`
```
