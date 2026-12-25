---
id: 'TASK-0041'
title: "Put weather.stephenmccray.com behind the sign-in gate"
status: Proposed
created: 2026-12-25
target_bc: infra
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 180
dependencies:
  - TASK-0006
  - TASK-0036
  - TASK-0037
  - TASK-0038
  - TASK-0039
  - TASK-0040
governing_adrs:
  - ADR-0015
  - ADR-0017
  - ADR-0018
governing_prds:
  - PRD-0010
governing_stories:
  - US-0041
mutation_scope:
  - infra/lib/weather-stack.ts
---

# TASK-0041: Put weather.stephenmccray.com behind the sign-in gate

## Summary
Bump platform-cdk to the 0.3.0 SHA and pass `viewerGate` to `createEdgeRouting` in `WeatherStack`.
- **Gate settings:** cookie `lw_site`, login URL `/api/v1/auth/login`, and `jsonPathPatterns: ["/data/*"]`.
- **KeyValueStore:** grant the Lambda role nothing on it. Only the rotation script, run by the deploy role or the owner, writes it.
- **platform-ci:** bump the pin and set `smoke-spa-expect-redirect: /api/v1/auth/login` in `deploy.yml` and `canary.yml`.
- **Cutover runbook (`docs/how-to/deploy-to-aws.md`):** seed `SITE_SESSION_KEYS` and the first KVS key with `scripts/rotate_site_key.py`, deploy, sign in, then verify anonymously.
- **Allow-list:** to let family in, add their accounts to `OWNER_EMAILS` and to identity-service `ALLOWED_EMAILS`. The site has one role.

## Problem Statement & Context
The static read models stay behind CloudFront caching. The gate runs on viewer-request, before the cache, so cached objects are only ever served to verified viewers, and ADR-0018's "page views never touch the database" still holds.

The S3 origin is reachable only through OAC, so there is no bypass. Cost is a CloudFront Function invocation plus a KVS read per request: fractions of a cent a month at household traffic. Confirm against CloudFront pricing at refinement.

Sign-in itself hits the Lambda, so the 14.5 s cold start seen on the first request after a deploy now shows on first visits. Consider slimming the image in the same milestone.

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0041`](../../user_stories/accepted/us-0041-put-weatherstephenmccraycom-behind-the-sign-in-gat.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: Anonymous visitor cannot fetch the dashboard or read models
  Given the deployed gated stack
  When an anonymous client requests `/`, `/history` and `/data/now.json`
  Then it gets `302` to the login route for the pages and `401` for the JSON, and no response body contains weather data
```

```gherkin
Scenario: Signed-in owner loads the dashboard from the edge
  Given the owner has signed in
  When they load `/`
  Then the SPA and `/data/*` are served from CloudFront with an `x-cache` hit on the second load
```

```gherkin
Scenario: Deploy smoke check passes against the gated site
  Given a push to `main`
  When `deploy.yml` runs
  Then the live smoke check passes with `healthz` `db: ok` and `spa_html` redirecting to `/api/v1/auth/login`, and the CDK template test asserts the gate is on every non-API behaviour
```

## Mutation Testing Scope
- Target module: `infra/lib/weather-stack.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- The CDK test enumerates every behaviour: `/api/*` and `/healthz` have no gate, and all others do.

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 180
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- Upstream-first (ADR-0017): consume TASK-0036 and TASK-0037 only by 40-character SHA pins, never by copying code.
