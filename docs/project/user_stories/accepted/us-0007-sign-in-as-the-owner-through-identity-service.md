---
id: '0007'
title: "Sign in as the owner through identity-service"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "composition"
feature: "FEAT-COMP-07"
governing_prd: "PRD-0003"
scenarios:
  - "Owner sees precise location"
  - "Owner signs in with Google through identity-service"
  - "Mutations without CSRF token are rejected"
---

# US-0007 — Sign in as the owner through identity-service

## Governing PRD
- [`PRD-0003: Owner Sign-In and Home Location Privacy`](../../product/accepted/prd-0003-owner-sign-in-and-home-location-privacy.md)

## User Story

**As** Wren,
**I want** sign in as the owner through identity-service,
**So that** owner-only panels (precise location, sensors, admin) behind the shared identity service.

## Acceptance Criteria

```gherkin
Scenario: Owner signs in with Google through identity-service
  Given the identity sandbox seeded with `local-weather-web`
  When the owner completes `/api/v1/auth/login` -> callback
  Then `GET /api/v1/auth/me` returns the owner's `sub` and session cookies are `HttpOnly; Secure; SameSite=Lax`

Scenario: Owner sees precise location
  Given a signed-in owner session
  When calling `GET /api/v1/location?precision=exact`
  Then the full configured coordinates are returned
  And an anonymous call with `precision=exact` answers `401`

Scenario: Mutations without CSRF token are rejected
  Given a signed-in session
  When a `POST` arrives without `X-CSRF-Token`
  Then the API answers `403` as RFC 7807 Problem Details
```
