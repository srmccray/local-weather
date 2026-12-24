---
id: 'TASK-0006'
title: "Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com"
status: Refined
created: 2026-12-24
target_bc: infra
target_release: M2
slice_type: feat
persona: "Wren"
expected_lines: 350
dependencies:
  - TASK-0001
  - TASK-0005
governing_adrs:
  - ADR-0017
  - ADR-0019
governing_prds:
  - PRD-0002
governing_stories:
  - US-0006
mutation_scope:
  - infra/lib/weather-stack.ts
---

# TASK-0006: Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com

## Summary
Create `infra/` (CDK v2 TypeScript) composing `createSiteBucket`, `createApiRepository`, `createContainerFunction`, `createEdgeRouting` (custom domain `weather.stephenmccray.com`), `ApiMonitoring`, `createScheduledInvocation` and `emitStandardOutputs`, plus `GitHubOidcRoleStack`. Wire `deploy.yml`/`canary.yml`/`deploy-pages.yml` as thin callers of platform-ci reusable workflows and follow platform-cdk's bootstrap runbook for the first image seed.

## Problem Statement & Context
Use platform-cdk defaults (no `ids` overrides; those exist only for the two migrated services). This is the first Project #3 run of platform-cdk `bootstrap-project.md` steps 3-5, so fix that page upstream if reality differs. Use `check-db-mode: daily-hour` on the canary so probes do not wake Neon; frequent probes hit `/healthz` and the static `now.json` only.

- Governing PRD: [`PRD-0002: Low-Cost Serverless Hosting at weather.stephenmccray.com`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)
- Governing story: [`US-0006`](../../user_stories/accepted/us-0006-compose-weatherstack-from-sha-pinned-platform-cdk.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Stack synthesizes with standard outputs and the schedule
  Given `infra/` with the pinned platform-cdk SHA
  When running `npm --prefix infra test`
  Then the template contains the CloudFront alias `weather.stephenmccray.com`, one Scheduler schedule, and the standard output keys

Scenario: Live smoke check passes after first deploy
  Given the first-deploy runbook completed and `ENABLE_SMOKE_CHECK=true`
  When `deploy.yml` runs on `main`
  Then `platform-ci smoke-check --base-url https://weather.stephenmccray.com` reports `/healthz` 200
```

## Mutation Testing Scope
- Target module: `infra/lib/weather-stack.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- CDK assertions over the synthesized template (no Hypothesis for infra).

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
