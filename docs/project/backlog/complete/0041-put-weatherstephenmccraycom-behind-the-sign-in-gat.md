---
id: 'TASK-0041'
title: "Put weather.stephenmccray.com behind the sign-in gate"
status: Complete
prs: ["#29"]
created: 2026-12-25
target_bc: infra
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 160
dependencies:
  - TASK-0006
  - TASK-0036
  - TASK-0037
  - TASK-0038
  - TASK-0039
  - TASK-0040
governing_adrs:
  - ADR-0017
  - ADR-0018
governing_prds:
  - PRD-0010
governing_stories:
  - US-0041
mutation_scope: []
---

# TASK-0041: Put weather.stephenmccray.com behind the sign-in gate

## Summary
The pins are already in place: platform-cdk 0.3.0 (`b3900b4…`, #26) and platform-ci 0.3.0 (`7617f73…`, #25). No bump is needed.

**`infra/lib/weather-stack.ts`**
- Pass `viewerGate` to `createEdgeRouting`:
  ```ts
  viewerGate: { signInPath: "/api/v1/auth/resume", cookieName: SITE_COOKIE, jsonPathPatterns: [`/${READ_MODEL_PREFIX}/*`] }
  ```
  `SITE_COOKIE` is the exported constant `"lw_site"`.
- Emit a `SiteKeyValueStoreArn` CfnOutput from `edge.viewerGate.keyValueStore`, for `rotate_site_key.py sync`.
- Grant the Lambda role nothing on the KeyValueStore. Only the owner's rotation script writes it.

**`.github/workflows/deploy.yml` and `canary.yml`**
- Set `smoke-spa-expect-redirect: "/api/v1/auth/resume"`.

**Runbook** (`docs/how-to/deploy-to-aws.md`, new section "Private-site cutover")
1. Before merging, run `rotate_site_key.py init` against prod SSM.
2. Merge. The deploy creates the store and the gate.
3. Run `rotate_site_key.py sync --kvs-arn <SiteKeyValueStoreArn output>`. Between the deploy and `sync`, the edge rejects every cookie, so a signed-in owner loops between `/resume` and the gate until `sync` runs. Nobody else can sign in, so the window only affects the owner.
4. Sign in and check the site.
5. Check the anonymous behaviour with `curl -sI`.

**Allow-list:** owner only (decided 2026-12-25). `OWNER_EMAILS` holds just the owner.

**`docs/reference/hosting.md`** describes the gate, the cookie and the cost.

## Problem Statement & Context
The gate runs on viewer-request, before the cache. Cached objects are served only to verified viewers, and ADR-0018's "page views never touch the database" still holds.

The S3 origin is OAC-only, so there is no bypass. `/api/*` and `/healthz` are never gated. The API enforces the session itself (TASK-0039).

**Cost** (checked against CloudFront pricing at refinement):
- CloudFront Functions cost $0.10 per 1M invocations, with 2M a month included in the CloudFront free tier.
- KeyValueStore reads cost $0.03 per 1M.
- Household traffic is a few thousand requests a month, which is effectively $0.

**Cold starts:** sign-in and resume hit the Lambda, so a cold start now shows on the first visit after idle. TASK-0045 already slimmed the image. Measure the cold `/resume` time in the runbook verification step, and file a follow-up only if it exceeds 5 s.

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0041`](../../user_stories/accepted/us-0041-put-weatherstephenmccraycom-behind-the-sign-in-gat.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. The CDK assertions in `infra/tests/stack.test.ts` check the synthesized template (ADR-0003, ADR-0009 §3). The live checks run through the deploy and canary smoke checks plus the runbook's `curl` steps.
2. `npm test` in `infra/` passes, and `cdk diff` in `pr-aws-preflight` shows only the gate, KVS, function and output changes.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. The runbook and `hosting.md` are updated.

## Acceptance Criteria

```gherkin
Scenario: The template gates every non-API behaviour
  Given the synthesized WeatherStack
  When the distribution's cache behaviours are enumerated
  Then the default behaviour's viewer-request function is the composed gate with `lw_site`, `/api/v1/auth/resume` and `/data/*`, the `/api/*` and `/healthz` behaviours have no gate, the Lambda role has no `cloudfront-keyvaluestore:*` permission, and a `SiteKeyValueStoreArn` output exists
```

```gherkin
Scenario: Anonymous visitor cannot fetch the dashboard or read models
  Given the deployed gated stack
  When an anonymous client requests `/`, `/history` and `/data/now.json`
  Then it gets `302` to `/api/v1/auth/resume?return_to=…` for the pages and `401` for the JSON, with `cache-control: no-store` and no weather data in any body
```

```gherkin
Scenario: Signed-in owner loads the dashboard from the edge
  Given the owner has signed in after `sync`
  When they load `/` twice
  Then the SPA is served from CloudFront with `x-cache: Hit from cloudfront` on the second load
```

```gherkin
Scenario: Deploy and canary smoke checks pass against the gated site
  Given a push to `main`
  When `deploy.yml` runs
  Then the live smoke check passes with `healthz` `db: ok` and `spa_html` redirecting to `/api/v1/auth/resume`, and the next canary run passes the same way
```

## Mutation Testing Scope
- None. ADR-0009 §3 verifies infra through CDK assertions, not mutation.

## Hypothesis Invariant Properties
- The CDK test enumerates every behaviour rather than spot-checking. `/api/*` and `/healthz` have no gate function, and every other behaviour does.

## Scope & Architectural Invariants
- Target bounded context: `infra` (single bounded context).
- estimated_lines: 160.
- Touched source files stay strictly under 500 lines (ADR-0002).
- Upstream-first (ADR-0017): consume `viewerGate` and `--spa-expect-redirect` only through the 40-character SHA pins, never by copying code.

## Completion Evidence (2026-12-25)

Merged in #29 (`feat(task-0041)`), deployed by run 51831875884. The live smoke check passed with `smoke-spa-expect-redirect: /api/v1/auth/resume`.

Anonymous `curl` against https://weather.stephenmccray.com:

| Path | Result |
|---|---|
| `/` | `302`, `location: /api/v1/auth/resume?return_to=%2F`, `cache-control: no-store` |
| `/history` | `302` to `/api/v1/auth/resume?return_to=%2Fhistory` |
| `/data/now.json` | `401`, `no-store` |
| `/healthz` | `200` |

With a valid `lw_site` cookie, after `sync` and a few seconds for the store to propagate, `/` answers `200 text/html` and a second load of `/history` reports `x-cache: Hit from cloudfront`. Until TASK-0031 publishes read models, `/data/now.json` answers `403` because the object is missing.

Note for the runbook: KeyValueStore writes take a few seconds to reach the edge, so a cookie can be refused briefly right after `sync` or `rotate`.
