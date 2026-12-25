---
id: 'TASK-0035'
title: "Register the local-weather-web OIDC client in identity-service"
status: Complete
prs:
  - 'srmccray/identity-service#64'
  - 'srmccray/identity-service#65'
  - 'srmccray/identity-service#66'
created: 2026-12-24
target_bc: composition
target_release: M2
slice_type: feat
persona: "Wren"
expected_lines: 60
dependencies: []
governing_adrs:
  - ADR-0015
  - ADR-0017
governing_prds:
  - PRD-0003
governing_stories:
  - US-0035
mutation_scope:
  - config/clients.local-weather.json (identity-service; validated by its client-lifecycle tests)
---

# TASK-0035: Register the local-weather-web OIDC client in identity-service

## Summary
Cross-repo task done in `srmccray/identity-service` through its own SpecOps flow: add `config/clients.local-weather.json` (`client_id: local-weather-web`, `display_name: Local Weather`, `allowed_auth_methods: [google]`, `is_public: true`, redirect URIs for `https://weather.stephenmccray.com/api/v1/auth/callback` and `http://localhost:5173/api/v1/auth/callback`), seed it in `config/dev-seed.json`, and deploy. Record the identity-service PR and release SHA here.

## Problem Statement & Context
Modelled on `config/clients.movie-ranking.json` and identity-service `docs/how-to/sdk/integration-guide.md`. This repo changes nothing until identity-service ships it, so its acceptance runs against the identity sandbox and the live discovery document.

- Governing PRD: [`PRD-0003: Owner Sign-In and Home Location Privacy`](../../product/accepted/prd-0003-owner-sign-in-and-home-location-privacy.md)
- Governing story: [`US-0035`](../../user_stories/accepted/us-0035-register-the-weather-app-with-the-shared-identity.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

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

## Mutation Testing Scope
- Target module: `config/clients.local-weather.json (identity-service; validated by its client-lifecycle tests)`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Covered by identity-service's own client manifest property tests.

## Scope & Architectural Invariants
- Target Bounded Context: `composition` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 60
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Delivered upstream as identity-service TASK-0086: PRs #64, #65 and #66. `local-weather-web` is seeded in production (a rerun reports `unchanged`), and `/oauth/authorize` returns 302 to Google.
