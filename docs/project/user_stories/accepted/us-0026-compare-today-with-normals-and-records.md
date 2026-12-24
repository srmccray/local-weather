---
id: '0026'
title: "Compare today with normals and records"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "analytics"
feature: "FEAT-ANAL-26"
governing_prd: "PRD-0007"
scenarios:
  - "Departure from normal is shown"
  - "A broken record is celebrated"
---

# US-0026 — Compare today with normals and records

## Governing PRD
- [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)

## User Story

**As** Wren,
**I want** compare today with normals and records,
**So that** answers to `is this normal?`, `how wet is this winter?` and `when was it last this cold?`.

## Acceptance Criteria

```gherkin
Scenario: Departure from normal is shown
  Given a normal high of 46 degF and an observed high of 52
  When the hero renders
  Then a chip reads `+6 degF vs normal`

Scenario: A broken record is celebrated
  Given an observed high above the record for the date
  When the climate card renders
  Then it shows `New record (old: 55 degF, 1934)`
```
