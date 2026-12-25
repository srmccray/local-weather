---
id: 'TASK-0004'
title: "Deliver dev.py up and doctor with offline recorded-fixture provider mode"
status: Complete
prs:
  - '3'
  - '6'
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
Add `scripts/dev.py up [--db sqlite|postgres] [--offline]` and `dev.py doctor --json`. `--offline` sets `PROVIDER_MODE=fixtures` so every provider adapter added later (TASK-0009 onward) resolves to its recorded-fixture fake, and no outbound network is used. Seeding a week of observations is added by TASK-0010 once the store exists.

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
Scenario: Offline stack starts with fixture providers
  Given a clean clone with `uv sync --locked`
  When running `uv run python scripts/dev.py up --db sqlite --offline`
  Then `GET /healthz` reports `provider_mode: fixtures` and `database: sqlite`
  And the API process makes no outbound HTTP requests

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

## Completion Evidence
- Group A, PR #3, commit `61ec569`. `scripts/dev.py up` (sqlite or postgres, `--offline`) and `doctor` (`--json`) are in place, and fixtures mode blocks non-loopback URLs (`core.outbound`). Commit `9f41838` (PR #6) pinned the Node 22 boundary.
