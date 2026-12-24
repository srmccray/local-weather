---
id: 'TASK-0004'
title: "Deliver dev.py up and doctor with offline recorded-fixture provider mode"
status: Refined
created: 2026-12-24
target_bc: core
target_release: M1
slice_type: feat
persona: "Dev"
expected_lines: 300
dependencies:
  - TASK-0001
  - TASK-0003
governing_adrs:
  - ADR-0020
  - ADR-0013
governing_prds:
  - PRD-0001
governing_stories:
  - US-0004
mutation_scope:
  - scripts/dev_checks.py
---

# TASK-0004: Deliver dev.py up and doctor with offline recorded-fixture provider mode

## Summary
Add `scripts/dev.py up [--db sqlite|postgres] [--offline]` and `dev.py doctor --json`. `--offline` swaps every provider adapter for its recorded-fixture fake and seeds a week of observations so the dashboard renders with no network.

## Problem Statement & Context
Mirrors movie-ranking's 2-minute DX target and its `LocalIssuer` offline identity mode (via sibling `../identity-service` sandbox when not offline).

- Governing PRD: [`PRD-0001: Platform Foundation, Guardrails and Local Developer Experience`](../../product/accepted/prd-0001-platform-foundation-guardrails-and-local-developer-experienc.md)
- Governing story: [`US-0004`](../../user_stories/accepted/us-0004-deliver-dev-py-up-and-doctor-with-offline-recorded.md)
- Persona: Dev

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Offline stack renders a populated dashboard
  Given a clean clone with `uv sync --locked`
  When running `uv run python scripts/dev.py up --db sqlite --offline`
  Then `GET /api/v1/now` returns a fixture-backed observation without any outbound HTTP

Scenario: Doctor pinpoints a missing prerequisite
  Given Node is not on PATH
  When running `uv run python scripts/dev.py doctor --json`
  Then the JSON report marks the `node` check `fail` with a remediation hint
```

## Mutation Testing Scope
- Target module: `scripts/dev_checks.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Doctor report: any combination of check results serializes to valid JSON with a deterministic overall status.

## Scope & Architectural Invariants
- Target Bounded Context: `core` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
