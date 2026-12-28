---
id: 'TASK-0053'
title: "Enforce a Content Security Policy on the site"
status: Complete
prs: ["#72", "#73", "#74"]
created: 2026-12-25
target_bc: web
target_release: M7
slice_type: feat
persona: "Wren"
expected_lines: 180
dependencies:
  - TASK-0052
governing_adrs:
  - ADR-0017
  - ADR-0026
  - ADR-0016
governing_prds:
  - PRD-0010
governing_stories:
  - US-0053
mutation_scope: []
---

# TASK-0053: Enforce a Content Security Policy on the site

## Summary
Adopt TASK-0052. Bump the platform-cdk pin to `v0.4.0`'s 40-character SHA and enforce one policy that the edge and the test servers share.

- **One source:** `web/csp.json` holds the directives. The CDK stack and the Vite dev and preview servers both read it, so the headers a test sees are the ones prod sends.
  ```
  default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: https://tilecache.rainviewer.com;
  connect-src 'self' https://api.rainviewer.com; worker-src 'self'; manifest-src 'self';
  font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'
  ```
- **Rollout:** deploy once with `reportOnly`, check the browser console and the e2e violation listener, then switch to enforcing in the same PR's last commit. Prod evidence covers both steps.
- **e2e:** both Playwright servers send the policy. A shared fixture fails any test whose page logs a `securitypolicyviolation`, so every existing spec becomes a CSP test. The radar test proves the RainViewer index and tiles load under it, and the PWA project proves the worker and manifest do.
- **No inline code.** The Vite build emits no inline script or style today. React's `style` props go through the CSSOM, which `style-src 'self'` allows. A lint check fails `index.html` if an inline `<script>` or `<style>` appears.

**Docs:** `hosting.md` (headers, the policy file, how to add an origin), `web-frontend.md` (replace the "missing CSP" note), `SECURITY.md`.

## Problem Statement & Context
The site is private, but it renders third-party radar images and runs a service worker that caches pages. A CSP limits what an injected script could load or send, and `frame-ancestors 'none'` stops clickjacking of the signed-in dashboard.

- Governing PRD: [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0053`](../../user_stories/accepted/us-0053-enforce-a-content-security-policy-on-the-site.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Every page loads under the enforced policy
  Given the dev and preview servers send the policy from csp.json
  When the Playwright suite runs
  Then no test page reports a securitypolicyviolation
```

```gherkin
Scenario: Radar still loads
  Given the enforced policy
  When the radar card plays
  Then the RainViewer index and tiles load and no violation is reported
```

```gherkin
Scenario: Prod sends the headers
  Given the deployed stack
  When an unsigned request is made for /api/v1/healthz and a signed one for /
  Then both responses carry the CSP, HSTS, nosniff, the referrer policy and frame denial
```

## Mutation Testing Scope
- No new Python domain logic. The policy is data (`csp.json`), checked by the e2e violation listener and a CDK template assertion (`infra/tests`).

## Hypothesis Invariant Properties
- Not applicable. A test parses `csp.json` and asserts that every directive is from an allow list, with no `'unsafe-inline'`, no `'unsafe-eval'` and no `*`.

## Scope & Architectural Invariants
- Target Bounded Context: `web` and `infra`.
- Estimated Implementation Diff: about 180 lines.
- Depends on platform-cdk `v0.4.0` (TASK-0052). The pin is bumped by SHA only.
- No new dependencies.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- Origins the browser contacts, checked 2026-12-25: same-origin `/api`, `/data`, `/assets`, `/icons`, `/sw.js`; `https://api.rainviewer.com` (index fetch, credential-less, no-referrer); `https://tilecache.rainviewer.com` (tiles via `<img>`). `https://www.rainviewer.com` is only a credit link, so it needs no directive. Sign-in is a top-level navigation to the identity service, which CSP does not restrict. The built `index.html` has a single external module script and no inline code.

## Completion Evidence (2026-12-27)

Shipped in three steps:

1. **#72 (report-only).** `web/csp.json` was the one policy for the edge (`sitePolicy()` in `weather-stack.ts`) and for the Vite dev and preview servers. The dev server uses a dev-only nonce. An auto `cspGuard` fixture fails any e2e test with a violation.
2. **#73 (enforce)** set `reportOnly: false`.
3. **#74** moved the policy to `infra/csp.json`. Deviation: #73's deploy skipped the CDK stage, which runs only on `infra/**`. A full deploy was dispatched by hand, and a policy change now deploys the edge by itself.

**Prod** (2026-12-28):
- **Headers.** `/healthz` and the gated `/` send an enforced `content-security-policy`, HSTS, `nosniff`, a strict referrer policy, `X-Frame-Options: DENY` and a `Permissions-Policy`. Unsigned requests still answer `302` for `/` and `401` for `/data/now.json`.
- **Headless check.** Signed in with a 5-minute owner session minted in memory, the dashboard loaded in full: 10 cards, the radar image, and a registered service worker, with **0** `securitypolicyviolation` events.
