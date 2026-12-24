---
id: '0001'
title: "Start a governed workspace with one command"
status: Accepted
created: 2026-12-24
persona: "Dev"
target_bc: "composition"
feature: "FEAT-COMP-01"
governing_prd: "PRD-0001"
scenarios:
  - "Health frontdoor reports the running service"
  - "platform-ci stays out of the runtime export"
  - "Local guardrails mirror CI"
---

# US-0001 — Start a governed workspace with one command

## Governing PRD
- [`PRD-0001: Platform Foundation, Guardrails and Local Developer Experience`](../../product/accepted/prd-0001-platform-foundation-guardrails-and-local-developer-experienc.md)

## User Story

**As** Dev,
**I want** start a governed workspace with one command,
**So that** a clone-to-running stack in about two minutes, offline-capable tests, and the same gates locally as in CI.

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
