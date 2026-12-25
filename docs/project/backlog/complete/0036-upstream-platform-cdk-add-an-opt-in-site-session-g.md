---
id: 'TASK-0036'
title: "Upstream platform-cdk: add an opt-in site-session gate to createEdgeRouting"
status: Complete
prs: ["platform-cdk#15", "platform-cdk#17"]
created: 2026-12-25
target_bc: infra
target_release: M3
slice_type: upstream
persona: "Wren"
expected_lines: 320
dependencies: []
governing_adrs:
  - ADR-0015
  - ADR-0017
governing_prds:
  - PRD-0010
governing_stories:
  - US-0036
mutation_scope:
  - src/edge-routing/viewer-gate.ts (platform-cdk)
---

# TASK-0036: Upstream platform-cdk: add an opt-in site-session gate to createEdgeRouting

## Summary
Add an opt-in `viewerGate` prop to platform-cdk's `createEdgeRouting`. When it is set:
- The fixed SPA-rewrite CloudFront Function becomes one composed `cloudfront-js-2.0` viewer-request function. A distribution allows only one function per event type, so the gate and the rewrite must share it.
- That function verifies an HS256 cookie (default name `lw_site`) against signing keys held in a CloudFront KeyValueStore, looked up by `kid`.
- On failure it answers `302` to a configurable sign-in URL (`/api/v1/auth/resume?return_to=<uri>`) for page requests, and `401` for paths matching `jsonPathPatterns` such as `/data/*`.
- On success it applies the existing SPA rewrite.
- The gate is associated with the default behaviour **and** every cached behaviour. The uncached `/api/*` and `/healthz` behaviours are never gated, so sign-in and health keep working.
- The construct exposes the `KeyValueStore`, so the consumer can write keys into it.

Ship it as platform-cdk 0.3.0. It is additive: without `viewerGate`, synthesized templates stay byte-identical.

## Problem Statement & Context
Research, 2026-12-25:
- **Only HMAC at the edge.** CloudFront Functions runtime 2.0 supports `crypto.createHmac` and KeyValueStore, and AWS publishes a KVS-backed HS256 JWT check as a reference example. Runtime 2.0 cannot do RSA, so the identity-service RS256 access token cannot be verified at the edge. The site therefore mints its own short HS256 cookie (TASK-0038).
- **The SPA rewrite is fixed today.** `createEdgeRouting` hard-codes the rewrite as runtime 1.0 inline code (`src/edge-routing/spa.ts`), with no hook for consumers. This must change upstream first (ADR-0017).
- **Lambda@Edge was rejected.** It is region-pinned, has cold starts and a JWKS fetch, and costs more per request.
- **CloudFront signed cookies were rejected.** They return a bare `403` instead of a redirect, the custom error response would apply to the whole distribution, and they need an RSA key-pair group. Both alternatives are compared in PRD-0010.

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0036`](../../user_stories/accepted/us-0036-upstream-platform-cdk-gate-the-cloudfront-distribu.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: Unsigned page request redirects to sign-in
  Given a synthesized stack with `viewerGate` enabled and the composed function under CloudFront's function test harness
  When a viewer requests `/history` with no `lw_site` cookie
  Then the function returns `302` with `Location: /api/v1/auth/resume?return_to=%2Fhistory`, and an unsigned `/data/now.json` request returns `401`
```

```gherkin
Scenario: Valid site cookie passes through to the cached SPA
  Given a KeyValueStore holding key `k1` and a cookie signed with `k1` that expires in the future
  When a viewer requests `/history`
  Then the request is forwarded with `uri` rewritten to `/index.html`; an expired, tampered or unknown-`kid` cookie is redirected instead
```

```gherkin
Scenario: API and health paths are never gated
  Given a gated distribution
  When the template is inspected
  Then the gate function is associated with the default and every cached behaviour but not with `/api/*` or `/healthz`, and with no `viewerGate` the template matches the 0.2.0 snapshot
```

## Mutation Testing Scope
- Target module: `src/edge-routing/viewer-gate.ts (platform-cdk)`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Any cookie whose signature, `exp` or `kid` is wrong is never forwarded (fast-check over mutated tokens).
- For any URI without a dot, a forwarded request is rewritten to `/index.html`, exactly as today.

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 320
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- Upstream-first (ADR-0017): changed in platform-cdk, released as 0.3.0, consumed by a 40-character SHA pin in TASK-0041.
- The function code stays under the 10 KB CloudFront Functions limit and is unit-tested by `cloudfront-js-2.0`-compatible tests in platform-cdk.
- It also needs a short update to `bootstrap-project.md`: seeding the first KVS key.

## Completion Evidence (2026-12-25)

Shipped upstream as platform-cdk TASK-0023 and released as **v0.3.0** (`b3900b491948b3d6d7b0faae8d7cea85842a218b`). local-weather pins it via #26.

How it differs from the plan above:
- **Cookie name:** the default is the generic `site_session`. TASK-0041 passes `cookieName: "lw_site"`.
- **Sign-in path check:** `signInPath` must fall under an ungated behaviour (`/api/*`), or synth throws.
- **Cached API behaviours:** they get a gate-only function without the rewrite.

**Key format for TASK-0038:**
- The KeyValueStore maps `kid` to an HMAC secret, used as a UTF-8 string.
- The cookie is `base64url(header).base64url(payload).base64url(HMAC-SHA256(secret, header.payload))`, unpadded, with header `{"alg":"HS256","kid":...}` and a numeric `exp` in seconds.

Seeding is documented in platform-cdk `docs/how-to/bootstrap-project.md#seed-viewer-gate-keys`.
