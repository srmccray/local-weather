---
id: '0035'
title: "Register the weather app with the shared identity service"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "composition"
feature: "FEAT-COMP-35"
governing_prd: "PRD-0003"
scenarios:
  - "The client is available in the identity sandbox"
  - "Unregistered redirect URIs are refused"
---

# US-0035 — Register the weather app with the shared identity service

## Governing PRD
- [`PRD-0003: Owner Sign-In and Home Location Privacy`](../../product/accepted/prd-0003-owner-sign-in-and-home-location-privacy.md)

## User Story

**As** Wren,
**I want** register the weather app with the shared identity service,
**So that** owner-only panels (precise location, sensors, admin) behind the shared identity service.

## Acceptance Criteria

```gherkin
Scenario: The client is available in the identity sandbox
  Given a sibling `../identity-service` sandbox started with its dev seed
  When an authorize request for `client_id=local-weather-web` with the localhost redirect URI
  Then the sandbox shows the Google sign-in for `Local Weather` instead of an `invalid_client` error

Scenario: Unregistered redirect URIs are refused
  Given the registered client
  When an authorize request uses `https://evil.example/callback`
  Then identity-service rejects it with `invalid_request`
```
