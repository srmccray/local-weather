---
id: 'TASK-0030'
title: "Accept local sensor readings with per-device tokens and source precedence"
status: Proposed
created: 2026-12-24
target_bc: sensors
target_release: M7
slice_type: feat
persona: "Rowan"
expected_lines: 350
dependencies:
  - SPIKE-0029
  - TASK-0010
governing_adrs:
  - ADR-0021
  - ADR-0022
  - ADR-0014
governing_prds:
  - PRD-0009
governing_stories:
  - US-0030
mutation_scope:
  - src/sensors/precedence.py
---

# TASK-0030: Accept local sensor readings with per-device tokens and source precedence

## Summary
`POST /api/v1/sensors/{device_id}/readings` authenticated by a hashed per-device token, mapping station fields to canonical variables, batching writes per the storage ADR, and a source-precedence rule so the hero prefers the home station when fresh and falls back to public stations.

## Problem Statement & Context
Governing PRD-0009 is an Idea; this task stays Proposed until the spike graduates and the PRD is accepted.

- Governing PRD: [`PRD-0009: Home Weather Station Ingestion`](../../product/idea/prd-0009-home-weather-station-ingestion.md)
- Governing story: [`US-0030`](../../user_stories/accepted/us-0030-accept-local-sensor-readings-with-per-device-token.md)
- Persona: Rowan

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Fresh home readings win
  Given a home reading 2 minutes old and a K0S9 reading 20 minutes old
  When `/api/v1/now` is called
  Then the hero source is `home`

Scenario: Bad tokens are rejected
  Given a request with an unknown device token
  When it posts readings
  Then the API answers `401` and stores nothing
```

## Mutation Testing Scope
- Target module: `src/sensors/precedence.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Precedence is deterministic for any set of candidate readings.

## Scope & Architectural Invariants
- Target Bounded Context: `sensors` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
