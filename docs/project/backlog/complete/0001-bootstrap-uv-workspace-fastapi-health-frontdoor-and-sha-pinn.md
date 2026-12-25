---
id: 'TASK-0001'
title: "Bootstrap uv workspace, FastAPI health frontdoor and SHA-pinned platform-ci"
status: Complete
prs:
  - '3'
created: 2026-12-24
target_bc: composition
target_release: M1
slice_type: feat
persona: "Dev"
expected_lines: 300
dependencies: []
governing_adrs:
  - ADR-0013
  - ADR-0014
  - ADR-0017
governing_prds:
  - PRD-0001
governing_stories:
  - US-0001
mutation_scope:
  - src/core/settings.py
---

# TASK-0001: Bootstrap uv workspace, FastAPI health frontdoor and SHA-pinned platform-ci

## Summary
Create `pyproject.toml` (Python 3.13, FastAPI, async SQLAlchemy 2, Alembic, pytest, pytest-bdd, Hypothesis, mutmut, ruff, mypy), a `src/composition` FastAPI app with `GET /healthz`, and adopt `platform-ci` as a dev-only dependency pinned by 40-char SHA. Run `platform-ci bootstrap` and `platform-ci hooks install`, and configure `[tool.platform_ci.*]` with this repo's bounded-context DAG.

## Problem Statement & Context
The repository is a fresh spec-ops scaffold. `movie-ranking-v2` (Archetype A in platform-ci's agent playbook) proved this exact sequence; follow `platform-ci/docs/how-to/agent-new-project-onboarding.md` rather than copying scripts. `platform-ci` must never appear in `uv export --no-dev`.

- Governing PRD: [`PRD-0001: Platform Foundation, Guardrails and Local Developer Experience`](../../product/accepted/prd-0001-platform-foundation-guardrails-and-local-developer-experienc.md)
- Governing story: [`US-0001`](../../user_stories/accepted/us-0001-start-a-governed-workspace-with-one-command.md)
- Persona: Dev

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Health frontdoor reports the running service
  Given the app is started with `uv run uvicorn composition.app:app`
  When a client calls `GET /healthz`
  Then the response is `200` with `{"status": "ok"}` and a `version` field

Scenario: platform-ci stays out of the runtime export
  Given the locked workspace
  When running `uv export --frozen --no-dev --no-editable`
  Then no line mentions `platform-ci`

Scenario: Local guardrails mirror CI
  Given a clean clone after `uv sync --locked` and `uv run platform-ci hooks install --repo .`
  When running `uv run platform-ci invariants --all` and `uv run platform-ci supply-chain`
  Then both exit `0`
```

## Mutation Testing Scope
- Target module: `src/core/settings.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Settings parsing: any env mapping with a valid `HOME_TZ` round-trips to the same `Settings` value object.

## Scope & Architectural Invariants
- Target Bounded Context: `composition` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Group A, PR #3, commit `7ca62b0`. The uv workspace, FastAPI `/healthz` frontdoor, SHA-pinned platform-ci and CI workflow landed on `main`; CI is green.
