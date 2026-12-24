---
id: '0004'
title: "Deliver dev.py up and doctor with offline recorded-fixture provider mode"
status: Accepted
created: 2026-12-24
persona: "Dev"
target_bc: "core"
feature: "FEAT-CORE-04"
governing_prd: "PRD-0001"
scenarios:
  - "Offline stack starts with fixture providers"
  - "Doctor pinpoints a missing prerequisite"
---

# US-0004 — Deliver dev.py up and doctor with offline recorded-fixture provider mode

## Governing PRD
- [`PRD-0001: Platform Foundation, Guardrails and Local Developer Experience`](../../product/accepted/prd-0001-platform-foundation-guardrails-and-local-developer-experienc.md)

## User Story

**As** Dev,
**I want** deliver dev.py up and doctor with offline recorded-fixture provider mode,
**So that** a clone-to-running stack in about two minutes, offline-capable tests, and the same gates locally as in CI.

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
