---
id: '0079'
title: "Inspect any stored record, and export what is on screen"
status: Accepted
created: 2026-12-27
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-79"
governing_prd: "PRD-0016"
scenarios:
  - "Exports never carry the home position"
---

# US-0079 — Inspect any stored record, and export what is on screen

## Governing PRD
- [`PRD-0016: Data Explorer`](../../product/accepted/prd-0016-data-explorer.md)

## User Story

**As** Wren,
**I want** the raw record and its provenance behind any point, and a CSV of the current view,
**So that** I can check a surprising value against what the provider actually sent.

## Acceptance Criteria

```gherkin
Scenario: Exports never carry the home position
  Given archived NWS and Open-Meteo payloads that echo the precise request position
  When Wren views a raw record and exports the current view as CSV
  Then no field in the record or the export holds the precise latitude, longitude or elevation
  And coordinate-bearing URLs show the town-level point instead
```
