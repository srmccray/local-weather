---
id: '0040'
title: "Gate the web app on the session instead of rendering anonymously"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "web"
feature: "FEAT-PRIV-05"
governing_prd: "PRD-0010"
scenarios:
  - "Anonymous visit lands on Google sign-in"
  - "Expired session returns to sign-in and back to the same page"
  - "Sign-out leaves no weather on screen"
---

# US-0040 — Gate the web app on the session instead of rendering anonymously

## Governing PRD
- [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)

## User Story

**As** Wren,
**I want** the app to go straight to sign-in when I am not signed in, and come back to where I was,
**So that** there is never a half-rendered anonymous dashboard with a sign-in button in the corner.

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
