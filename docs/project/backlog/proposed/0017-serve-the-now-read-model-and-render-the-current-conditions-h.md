---
id: 'TASK-0017'
title: "Serve the Now read model and render the current-conditions hero"
status: Proposed
created: 2026-12-24
target_bc: web
target_release: M4
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - TASK-0003
  - TASK-0031
governing_adrs:
  - ADR-0016
  - ADR-0022
  - ADR-0006
  - ADR-0018
  - ADR-0024
governing_prds:
  - PRD-0005
governing_stories:
  - US-0017
mutation_scope:
  - src/observations/now.py
---

# TASK-0017: Serve the Now read model and render the current-conditions hero

## Summary
Render the hero from the published `now.json` read model (TASK-0031), with `GET /api/v1/now` as the owner/dev fallback (best available observation by source precedence, feels-like, 3-hour pressure tendency, today's high/low and precipitation since local midnight, source and age) and the hero card: big temperature, condition, wind compass with gust, humidity/dew point, pressure arrow and a freshness chip.

## Problem Statement & Context
Freshness matters more than precision: show `Updated 12 min ago from Port Townsend (K0S9)` and degrade visibly when stale. Units default to US (degF, mph, inHg) with a toggle.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0017`](../../user_stories/accepted/us-0017-serve-the-now-read-model-and-render-the-current-co.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Hero shows the latest observation with provenance
  Given an observation recorded 12 minutes ago from `K0S9`
  When the owner opens `/`
  Then the hero shows the temperature in degF and the chip reads `12 min ago · Port Townsend`

Scenario: Stale data is flagged
  Given the newest observation is 3 hours old
  When the dashboard renders
  Then the freshness chip uses the warning style and announces `stale` to screen readers
```

## Mutation Testing Scope
- Target module: `src/observations/now.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Pressure tendency classification is antisymmetric: reversing a series flips rising/falling.

## Scope & Architectural Invariants
- Target Bounded Context: `web` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 380
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
