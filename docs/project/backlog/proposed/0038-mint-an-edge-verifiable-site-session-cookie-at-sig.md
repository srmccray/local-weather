---
id: 'TASK-0038'
title: "Mint an edge-verifiable site-session cookie at sign-in, refresh and sign-out"
status: Proposed
created: 2026-12-25
target_bc: composition
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 330
dependencies:
  - TASK-0007
governing_adrs:
  - ADR-0015
  - ADR-0021
governing_prds:
  - PRD-0010
governing_stories:
  - US-0038
mutation_scope:
  - src/composition/site_session.py
---

# TASK-0038: Mint an edge-verifiable site-session cookie at sign-in, refresh and sign-out

## Summary
Add `composition/site_session.py`, a pure module that mints and verifies `lw_site`.
- **Format:** a compact JWS with header `{"alg":"HS256","kid":<kid>}` and payload `{"v":1,"iat":…,"exp":…}`. The payload carries **no** email or subject, so the cookie identifies nobody.
- **When it is set:** the BFF sets it on `/callback` and re-mints it on `/refresh`, but only after the owner allow-list check passes. `/logout` clears it.
- **Attributes:** `Path=/`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Max-Age` 12 h.
- **Keys:** they live in SSM as `/local-weather/prod/SITE_SESSION_KEYS`, a JSON map of `kid` to secret plus an `active` kid.
- **Rotation:** `scripts/rotate_site_key.py` writes a new key to SSM **and** the distribution's KeyValueStore, then retires the old one after 12 h. Rotating it immediately instead revokes every session at once, which is the kill switch.

This task records **ADR-0025: Private Site Behind an Edge-Verified Session Cookie**. ADR-0025 supersedes ADR-0015 §3 ("anonymous access is allowed"), updates ADR-0018 §1 ("public page views" becomes "page views"), and updates ADR-0021 (no anonymous location projection remains).

## Problem Statement & Context
The existing session cookies cannot do this job:
- `lw_access_token` is scoped to `Path=/api` and is RS256, so the edge can neither see it on page requests nor verify it.
- The refresh cookie is scoped to `/api/v1/auth/refresh`.

A separate, short-lived, HMAC-signed site cookie fits within CloudFront Functions limits. It is re-minted on refresh so an active owner never notices it.

**Decided (2026-12-25): silent resume.** Add `GET /api/v1/auth/resume?return_to=…`:
- With a valid refresh token, it exchanges that token, re-checks `OWNER_EMAILS`, re-mints the access, site and CSRF cookies, and `302`s to the sanitized `return_to`.
- Otherwise it `302`s to `/api/v1/auth/login` with the same `return_to`.

The refresh cookie path widens to `/api/v1/auth`. `resume` is a top-level GET that only refreshes the caller's own session and never accepts a token from the query, so it needs no CSRF token. The edge gate's login URL becomes `/api/v1/auth/resume`.

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0038`](../../user_stories/accepted/us-0038-mint-a-site-session-cookie-at-sign-in-that-the-edg.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: Sign-in sets the site cookie
  Given the identity-client test issuer and an owner `owner@example.com`
  When the owner completes `/api/v1/auth/login` → `/api/v1/auth/callback`
  Then the response sets `lw_site` with `Path=/; HttpOnly; Secure; SameSite=Lax`, and the cookie verifies with the active key and expires within 12 h
```

```gherkin
Scenario: Refresh re-mints the site cookie
  Given a signed-in owner whose `lw_site` is about to expire
  When the SPA calls `POST /api/v1/auth/refresh` with a valid CSRF header
  Then a new `lw_site` with a later `exp` is set alongside the new access token
```

```gherkin
Scenario: Sign-out clears the site cookie
  Given a signed-in owner
  When `POST /api/v1/auth/logout` is called
  Then `lw_site`, the access, refresh and CSRF cookies are all cleared
```

```gherkin
Scenario: Resume re-mints a lapsed site cookie without a Google round trip
  Given a signed-in owner whose `lw_site` has expired but whose refresh token is valid
  When the browser follows the edge redirect to `GET /api/v1/auth/resume?return_to=%2Fhistory`
  Then the response sets a fresh `lw_site` and access cookie and redirects to `/history` without contacting `/oauth/authorize`
```

```gherkin
Scenario: Resume without a refresh token starts sign-in
  Given a browser with no refresh cookie
  When it requests `GET /api/v1/auth/resume?return_to=%2Fhistory`
  Then it is redirected to `/api/v1/auth/login?return_to=%2Fhistory`
```

```gherkin
Scenario: A non-owner never receives a site cookie
  Given a Google account that identity-service authenticates but that is not in `OWNER_EMAILS`
  When it completes the callback
  Then the response is the existing 403 Problem Details and sets no `lw_site` cookie
```

## Mutation Testing Scope
- Target module: `src/composition/site_session.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- `verify(mint(k, exp)) == ok` for any key and future `exp`; flipping any byte of the header, payload or signature fails verification.
- Minted tokens never contain the owner's email or `sub` (asserted over generated principals).

## Scope & Architectural Invariants
- Target Bounded Context: `composition` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 260
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- No identity-service change is needed: the access token is still verified offline in the BFF.
- The key value must never be logged. `Settings.site_session_keys` uses `repr=False`, like the other secrets.
