---
id: 'TASK-0024'
title: "Add marine conditions for Saratoga Passage and Admiralty Inlet"
status: Proposed
created: 2026-12-24
target_bc: forecasts
target_release: M5
slice_type: feat
persona: "Wren"
expected_lines: 280
dependencies:
  - TASK-0012
governing_adrs:
  - ADR-0020
  - ADR-0023
governing_prds:
  - PRD-0006
governing_stories:
  - US-0024
mutation_scope:
  - src/forecasts/marine.py
---

# TASK-0024: Add marine conditions for Saratoga Passage and Admiralty Inlet

## Summary
Collect the NWS marine zone forecast text for `PZZ133` and Open-Meteo marine waves and sea-surface temperature near the home shoreline; expose `GET /api/v1/marine` and a marine card (wind, waves, small-craft advisories).

## Problem Statement & Context
Useful for boating, beach walks and storm watching; small-craft advisories come through the alert feed (TASK-0013).

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0024`](../../user_stories/accepted/us-0024-add-marine-conditions-for-saratoga-passage-and-adm.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Marine card shows the zone forecast
  Given a recorded `PZZ133` forecast fixture
  When a client calls `GET /api/v1/marine`
  Then the response includes today's wind and wave text and the source zone

Scenario: Small-craft advisory surfaces on the card
  Given an active Small Craft Advisory for PZZ133
  When the marine card renders
  Then the advisory headline is shown
```

## Mutation Testing Scope
- Target module: `src/forecasts/marine.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Marine text parsing never drops a period for any well-formed zone forecast.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 280
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
