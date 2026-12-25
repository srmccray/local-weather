---
id: '0038'
title: "Mint a site-session cookie at sign-in that the edge can verify"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "composition"
feature: "FEAT-PRIV-03"
governing_prd: "PRD-0010"
scenarios:
  - "Sign-in sets the site cookie"
  - "Refresh re-mints the site cookie"
  - "Sign-out clears the site cookie"
  - "Resume re-mints a lapsed site cookie without a Google round trip"
  - "Resume without a refresh token starts sign-in"
  - "A non-owner never receives a site cookie"
---

# US-0038 — Mint a site-session cookie at sign-in that the edge can verify

## Governing PRD
- [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)

## User Story

**As** Wren,
**I want** signing in to also give my browser a site-session cookie that CloudFront can check,
**So that** the edge can let me in without calling Lambda or identity-service on every page view.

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
