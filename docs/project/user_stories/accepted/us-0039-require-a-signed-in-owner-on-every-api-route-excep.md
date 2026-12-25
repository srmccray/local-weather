---
id: '0039'
title: "Require a signed-in owner on every API route except sign-in and health"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "composition"
feature: "FEAT-PRIV-04"
governing_prd: "PRD-0010"
scenarios:
  - "Anonymous API call is refused"
  - "Signed-in owner reads the exact location"
  - "Health stays public"
---

# US-0039 — Require a signed-in owner on every API route except sign-in and health

## Governing PRD
- [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)

## User Story

**As** Wren,
**I want** every weather API route to require my session,
**So that** the API cannot be read anonymously, even by calling the API Gateway URL directly and bypassing CloudFront.

## Acceptance Criteria

```gherkin
Scenario: Anonymous API call is refused
  Given no session cookies
  When `GET /api/v1/observations?station=K0S9` and `GET /api/v1/location` are called
  Then both answer `401` Problem Details and neither opens a database session
```

```gherkin
Scenario: Signed-in owner reads the exact location
  Given a signed-in owner and precise home coordinates configured
  When `GET /api/v1/location` is called
  Then it returns the configured coordinates with `precision: exact`
```

```gherkin
Scenario: Health stays public
  Given no session cookies
  When `GET /healthz` and `GET /healthz?check_db=true` are called
  Then both answer `200` as before
```
