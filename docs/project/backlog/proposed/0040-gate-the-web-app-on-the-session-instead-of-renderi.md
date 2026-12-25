---
id: 'TASK-0040'
title: "Gate the web app on the session instead of rendering anonymously"
status: Proposed
created: 2026-12-25
target_bc: web
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 240
dependencies:
  - TASK-0039
governing_adrs:
  - ADR-0015
governing_prds:
  - PRD-0010
governing_stories:
  - US-0040
mutation_scope:
  - web/src/auth/
---

# TASK-0040: Gate the web app on the session instead of rendering anonymously

## Summary
Boot the SPA behind a session gate.
- **On load:** call `GET /api/v1/auth/me`. On `401`, call `location.assign('/api/v1/auth/login?return_to=' + current path)` and render nothing but a minimal "Signing you in…" state.
- **Session expiry:** the existing single-flight refresh handles it. If refresh fails, redirect to login the same way.
- **Sign-out:** remove the anonymous header and sign-in button and keep sign-out. After `POST /logout`, redirect to the login route.
- **Read models:** fetches of `/data/*.json` (TASK-0031) treat a `401` exactly like an API `401`.
- **PWA (TASK-0020):** the service worker must never cache a redirect or a `401`. An offline last-known snapshot is served only to a device that already had a session.

## Problem Statement & Context
The edge redirects unsigned page loads before the SPA is even served, so this gate is the second line of defence. It covers an expired `lw_site` on a cached tab and a session revoked while the page is open.

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0040`](../../user_stories/accepted/us-0040-gate-the-web-app-on-the-session-instead-of-renderi.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: Anonymous visit lands on Google sign-in
  Given a browser with no cookies (Playwright against the dev server with the identity-client test issuer)
  When it opens `/history`
  Then it is sent to `/api/v1/auth/resume?return_to=%2Fhistory`, which falls back to Google sign-in and no weather values are ever painted
```

```gherkin
Scenario: Expired session returns to sign-in and back to the same page
  Given a signed-in owner on `/history` whose refresh token has expired
  When the next API call answers `401` and refresh fails
  Then the browser goes to sign-in and, after signing in, returns to `/history`
```

```gherkin
Scenario: Sign-out leaves no weather on screen
  Given a signed-in owner
  When they choose Sign out
  Then the session cookies are cleared, the page navigates to sign-in, and the Axe accessibility scan of the signing-in state passes
```

## Mutation Testing Scope
- Target module: `web/src/auth/`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- `return_to` built by the SPA always passes the BFF's `sanitize_return_to` unchanged for same-origin paths.

## Scope & Architectural Invariants
- Target Bounded Context: `web` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 240
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- Keep the existing tokens and layout; only the shell's boot and header change.
