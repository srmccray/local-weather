---
id: '0036'
title: "Upstream platform-cdk: gate the CloudFront distribution behind a signed site-session cookie"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "infra"
feature: "FEAT-PRIV-01"
governing_prd: "PRD-0010"
scenarios:
  - "Unsigned page request redirects to sign-in"
  - "Valid site cookie passes through to the cached SPA"
  - "API and health paths are never gated"
---

# US-0036 — Upstream platform-cdk: gate the CloudFront distribution behind a signed site-session cookie

## Governing PRD
- [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)

## User Story

**As** Wren,
**I want** every page and read model on the distribution to require a valid site-session cookie at the edge,
**So that** nobody can see the weather, or fetch the JSON behind it, without signing in first.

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
