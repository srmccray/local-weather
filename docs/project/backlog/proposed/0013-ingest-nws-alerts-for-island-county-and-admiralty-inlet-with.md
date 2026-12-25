---
id: 'TASK-0013'
title: "Ingest NWS alerts for Island County and Admiralty Inlet with history"
status: Proposed
created: 2026-12-24
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0009
  - TASK-0011
governing_adrs:
  - ADR-0020
  - ADR-0023
governing_prds:
  - PRD-0004
governing_stories:
  - US-0013
mutation_scope:
  - src/forecasts/alerts.py
---

# TASK-0013: Ingest NWS alerts for Island County and Admiralty Inlet with history

## Summary
Collect active alerts for land zone `WAZ333` (Island County), marine zones `PZZ133` (Northern Inland Waters, which covers Saratoga Passage and Holmes Harbor on Greenbank's east shore) and `PZZ134` (Admiralty Inlet, west shore), and county `WAC029` every collector run; persist each alert by its CAP `id` with onset/ends/expires and supersession (`references`). Expose `GET /api/v1/alerts?active=true` and alert history.

## Problem Statement & Context
Coastal Flood Advisories and Watches (king tides), wind advisories, and winter weather statements are the most relevant hazards for a Whidbey home; one was active while this backlog was written.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0013`](../../user_stories/accepted/us-0013-ingest-nws-alerts-for-island-county-and-admiralty.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Active alerts are served in severity order
  Given fixtures with a Coastal Flood Advisory and a Special Weather Statement
  When a client calls `GET /api/v1/alerts?active=true`
  Then the advisory is listed first with its headline, onset and ends times

Scenario: Superseded alerts leave the active list
  Given an advisory later referenced by an update
  When the update is ingested
  Then only the update is active and the original is kept in history
```

## Mutation Testing Scope
- Target module: `src/forecasts/alerts.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Severity ordering is a total order consistent for any permutation of alerts.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **Zones:** checked with `/zones?type=marine&point=…`. Saratoga Passage near Greenbank resolves to **PZZ133** and Admiralty Inlet to **PZZ134**; the summary previously paired PZZ133 with Admiralty Inlet. Also include fire-weather zone **WAZ653** (from `/points`), which carries red flag warnings.
- **One request:** `/alerts/active?zone=WAZ333,WAC029,PZZ133,PZZ134,WAZ653` answers 200 with the union.
