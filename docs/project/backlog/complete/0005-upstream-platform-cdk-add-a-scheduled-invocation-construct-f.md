---
id: 'TASK-0005'
title: "Upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases"
status: Complete
prs:
  - 'srmccray/platform-cdk#2'
  - 'srmccray/platform-cdk#3'
created: 2026-12-24
target_bc: infra
target_release: M2
slice_type: feat
persona: "Dev"
expected_lines: 250
dependencies: []
governing_adrs:
  - ADR-0017
  - ADR-0019
governing_prds:
  - PRD-0002
governing_stories:
  - US-0005
mutation_scope:
  - src/scheduling/ (platform-cdk)
---

# TASK-0005: Upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases

## Summary
Cross-repo task executed in `srmccray/platform-cdk` first (upstream-first, ADR-0015 there): add `createScheduledInvocation` (EventBridge Scheduler targeting a Lambda alias with a JSON payload, flexible window, retry policy and DLQ) with consumer-parity and cdk-nag tests, cut a release, and record its SHA in `docs/reference/releases.md`.

## Problem Statement & Context
platform-cdk exports OIDC, edge routing, serverless API and monitoring modules but nothing that runs a function on a timer. This app is the first consumer that needs one; copying construct code into `infra/` is forbidden by platform-cdk's invariants.

- Governing PRD: [`PRD-0002: Low-Cost Serverless Hosting at weather.stephenmccray.com`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)
- Governing story: [`US-0005`](../../user_stories/accepted/us-0005-upstream-platform-cdk-add-a-scheduled-invocation-c.md)
- Persona: Dev

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Schedule targets the live alias, not $LATEST
  Given a stack composing `createContainerFunction` and `createScheduledInvocation` with `rate(1 hour)`
  When synthesizing the template
  Then one `AWS::Scheduler::Schedule` targets the `live` alias ARN with the given payload and a retry policy

Scenario: Construct release is consumable by SHA
  Given the release SHA recorded in platform-cdk `releases.md`
  When installing it with `npm install --ignore-scripts` in `infra/`
  Then `npx tsc --noEmit` and `npx cdk synth` succeed
```

## Mutation Testing Scope
- Target module: `src/scheduling/ (platform-cdk)`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Schedule expressions: any valid `rate()`/`cron()` input yields exactly one schedule resource.

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 250
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Delivered upstream as platform-cdk TASK-0019: PRs #2 and #3, released as v0.2.0 at `7f2192fc450d33fcb33156b9bb7074d35a28441f` (additive). local-weather pins this SHA in Group E.
