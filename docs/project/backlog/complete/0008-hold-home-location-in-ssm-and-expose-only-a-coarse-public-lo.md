---
id: 'TASK-0008'
title: "Hold home location in SSM and expose only a coarse public location"
status: Complete
prs:
  - '4'
created: 2026-12-24
target_bc: core
target_release: M2
slice_type: feat
persona: "Wren"
expected_lines: 200
dependencies:
  - TASK-0001
governing_adrs:
  - ADR-0021
  - ADR-0022
governing_prds:
  - PRD-0003
governing_stories:
  - US-0008
mutation_scope:
  - src/core/location.py
---

# TASK-0008: Hold home location in SSM and expose only a coarse public location

## Summary
Add a `HomeLocation` value object loaded from `/local-weather/prod/HOME_LAT`, `HOME_LON`, `HOME_ELEVATION_M` (local `.env`), derived NWS grid/zones/stations config, and a `PublicLocation` projection rounded to 2 decimals and labelled `Greenbank, WA`. Add `scripts/check_location_leak.py` (wired into preflight and the pre-commit hook) that fails if the configured precise coordinates appear in tracked files. The owner-only `?precision=exact` view lands with sign-in in TASK-0007.

## Problem Statement & Context
The repository and its docs site are public. Provider lookups need coordinates, but the street address and precise coordinates must never be committed, logged, or returned by public endpoints.

- Governing PRD: [`PRD-0003: Owner Sign-In and Home Location Privacy`](../../product/accepted/prd-0003-owner-sign-in-and-home-location-privacy.md)
- Governing story: [`US-0008`](../../user_stories/accepted/us-0008-hold-home-location-in-ssm-and-expose-only-a-coarse.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Public endpoints never return precise coordinates
  Given HOME_LAT/HOME_LON set to a precise test location
  When an anonymous client calls `GET /api/v1/location`
  Then latitude and longitude are rounded to at most 2 decimals and the label is the town name

Scenario: Precise coordinates never reach tracked files
  Given a tracked file containing the configured precise coordinates
  When running `uv run python scripts/check_location_leak.py`
  Then it exits non-zero and names the file
```

## Mutation Testing Scope
- Target module: `src/core/location.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Rounding: for any lat in [-90,90] and lon in [-180,180], the public projection is within 0.006 degrees and has <=2 decimals.

## Scope & Architectural Invariants
- Target Bounded Context: `core` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 200
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Group B, PR #4, commit `badd314`. `HomeLocation` (with `repr=False`) and its public projection are rounded to 2 decimals, `GET /api/v1/location` is served, and the `check_location_leak.py` gate runs in pre-push, preflight and CI.
