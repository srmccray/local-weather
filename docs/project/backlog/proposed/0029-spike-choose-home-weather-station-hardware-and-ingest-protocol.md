---
id: 'SPIKE-0029'
title: "SPIKE: Choose home weather station hardware and ingest protocol"
status: Proposed
created: 2026-12-24
target_bc: sensors
target_release: M7
slice_type: spike
persona: "Rowan"
expected_lines: 0
dependencies:
  - TASK-0010
governing_adrs:
  - ADR-0014
  - ADR-0021
governing_prds:
  - PRD-0009
governing_stories:
  - US-0030
hypothesis: "An Ecowitt gateway posting the custom-server protocol to a signed HTTPS endpoint delivers readings every 60 s with no LAN relay and no vendor cloud dependency, at under $250 hardware cost."
timebox: "1d"
---

# SPIKE-0029: Choose home weather station hardware and ingest protocol

## Summary & Unanswered Question
Pick the station family and how readings reach the API, then write an ADR.

Candidates: Ecowitt gateways (custom-server HTTP upload, local LAN API), WeatherFlow Tempest (UDP broadcast and REST), Davis WeatherLink (cloud API v2). Also consider an always-on LAN relay (Raspberry Pi) pushing batches to reduce database wakes.

**Hypothesis:** An Ecowitt gateway posting the custom-server protocol to a signed HTTPS endpoint delivers readings every 60 s with no LAN relay and no vendor cloud dependency, at under $250 hardware cost.

## Timebox & Scope
- estimated_lines: 0 (throwaway spike sandbox)
- Timebox: 1d, in an isolated `spec-ops spike` sandbox; throwaway code only.
- Target Bounded Context: `sensors`.
- Governing PRD: [`PRD-0009`](../../product/idea/prd-0009-home-weather-station-ingestion.md).

## Graduation Criteria
1. A measured comparison table (monthly cost, cold-wake latency, storage growth, operational burden) for every option.
2. `spec-ops spike graduate SPIKE-0029 --result proven|disproven` synthesizes or updates the governing ADR and moves it to `accepted/`.
3. Follow-on tasks are re-pointed at the graduated ADR.
