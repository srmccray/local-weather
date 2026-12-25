---
id: 'TASK-0042'
title: "Check the home street address in the CI location-leak step"
status: Complete
prs: ["#14"]
created: 2026-12-25
target_bc: core
target_release: M2
slice_type: chore
persona: "Dev"
expected_lines: 20
dependencies:
  - TASK-0008
governing_adrs:
  - ADR-0021
governing_prds:
  - PRD-0003
governing_stories:
  - US-0042
mutation_scope: []
---

# TASK-0042: Check the home street address in the CI location-leak step

## Summary
Pass the existing `HOME_ADDRESS` repository secret to the CI step that runs `scripts/check_location_leak.py`, next to `HOME_LAT` and `HOME_LON` in `.github/workflows/ci.yml`. The secret already exists, the matching is case-insensitive, and the local pre-push hook already reads it from `.env`. Also mention the secret in `configure-the-home-location.md`.

## Problem Statement & Context
Found while setting the precise home location on 2026-12-25: CI passes only `HOME_LAT` and `HOME_LON`, so a commit pushed with `--no-verify` or from another machine would not be checked for the address.

- Governing PRD: [`PRD-0003`](../../product/accepted/prd-0003-owner-sign-in-and-home-location-privacy.md)
- Governing story: [`US-0042`](../../user_stories/accepted/us-0042-check-the-street-address-in-the-ci-location-leak-s.md)
- Persona: Dev

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: CI fails when a tracked file contains the home street address
  Given the `HOME_ADDRESS` secret is set
  When a PR adds a file containing that address in any letter case
  Then the "Check precise home location is absent" step fails and names the file
```

## Mutation Testing Scope
- No source module: configuration-only change.

## Hypothesis Invariant Properties
- None: no domain logic changes.

## Scope & Architectural Invariants
- Target Bounded Context: `core` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 20
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- Workflow-only change; no source module.

## Refinement (2026-12-25, Group F)
- `ci.yml`'s "Check precise home location is absent" step sets only `HOME_LAT`/`HOME_LON`. Add `HOME_ADDRESS: ${{ secrets.HOME_ADDRESS }}`; the secret was created on 2026-12-25.
- `scripts/check_location_leak.py` already reads `HOME_ADDRESS` and matches it case-insensitively. No script change.
- Docs: add the secret to the CI row of `docs/how-to/configure-the-home-location.md`.
- Verification is the CI run itself, which keeps passing with the real secret. Do not add a test containing the address.

## Completion Evidence (2026-12-25)

CI's location-leak step now also receives the `HOME_ADDRESS` secret (commit `42b552c`). The step passed on PR #14.
