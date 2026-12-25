---
id: '0001'
title: Platform Foundation, Guardrails and Local Developer Experience
status: Accepted
created: 2026-12-24
target_persona: Dev
component: core
---

# PRD-0001 — Platform Foundation, Guardrails and Local Developer Experience

## Who this is for

- **Dev**: a clone-to-running stack in about two minutes, offline-capable tests, and the same gates locally as in CI.
- **Quinn**: a web shell with tokens and accessibility checks before any feature lands.

## What the person cannot do today

- The repository is an empty spec-ops scaffold with no runtime, no CI gates and no web shell.

## What good looks like

1. `uv` workspace, FastAPI composition root and React/Vite shell mirror movie-ranking-v2's proven stack (ADR-0013, ADR-0016).
2. Guardrails, hooks and workflows come from SHA-pinned `platform-ci`, never copied scripts (ADR-0017).
3. `scripts/dev.py up --offline` renders a populated dashboard from recorded provider fixtures with zero network (ADR-0020).

## What this does not do

- A bespoke CI framework or local copies of platform-ci checks.

## Checkable Outcomes

1. `uv run python scripts/dev.py up --db sqlite --offline` serves a dashboard within 2 minutes on a fresh clone with only `uv` and Node installed.
2. `platform-ci invariants --all`, `supply-chain` and `specops-guard --check-graph` pass locally and in CI.
3. `uv export --no-dev` contains no CI tooling.

## Linked User Stories

- [`US-0001`: Start a governed workspace with one command](../../user_stories/accepted/us-0001-start-a-governed-workspace-with-one-command.md)
- [`US-0003`: Scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness](../../user_stories/accepted/us-0003-scaffold-react-typescript-and-vite-web-shell-with.md)
- [`US-0004`: Deliver dev.py up and doctor with offline recorded-fixture provider mode](../../user_stories/accepted/us-0004-deliver-dev-py-up-and-doctor-with-offline-recorded.md)

## Implementing Backlog Tasks

- [`TASK-0001`: Bootstrap uv workspace, FastAPI health frontdoor and SHA-pinned platform-ci](../../backlog/complete/0001-bootstrap-uv-workspace-fastapi-health-frontdoor-and-sha-pinn.md)
- [`TASK-0003`: Scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness](../../backlog/complete/0003-scaffold-react-typescript-and-vite-web-shell-with-tokens-gen.md)
- [`TASK-0004`: Deliver dev.py up and doctor with offline recorded-fixture provider mode](../../backlog/complete/0004-deliver-dev-py-up-and-doctor-with-offline-recorded-fixture-p.md)
- [`TASK-0046`: Adopt tagged first-party releases and auto-merged pin bumps](../../backlog/complete/0046-adopt-tagged-first-party-releases-and-auto-merged-p.md)
- [`TASK-0047`: Document release-driving commit messages and automated pin bumps for agents](../../backlog/complete/0047-document-release-driving-commit-messages-and-automa.md)
- [`TASK-0048`: Run pr-aws-preflight on every PR and keep auto-merge pin PRs up to date](../../backlog/complete/0048-run-pr-aws-preflight-on-every-pr-and-keep-auto-merg.md)
