---
id: 'TASK-0007'
title: "Add Stateless Cookie BFF sign-in routes using identity-client"
status: Complete
prs:
  - '2'
  - '6'
created: 2026-12-24
target_bc: composition
target_release: M2
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - TASK-0001
  - TASK-0035
  - TASK-0008
governing_adrs:
  - ADR-0015
  - ADR-0014
governing_prds:
  - PRD-0003
governing_stories:
  - US-0007
mutation_scope:
  - src/composition/auth_session.py
---

# TASK-0007: Add Stateless Cookie BFF sign-in routes using identity-client

## Summary
Add `/api/v1/auth/{login,callback,refresh,logout,me}` using SHA-pinned `identity-client`, with `X-CSRF-Token` double-submit, single-flight refresh, and blackbox tests via `identity_client.testing`.

## Problem Statement & Context
Copy movie-ranking-v2's proven BFF (ADR-0015/0016 there) and its single-flight refresh fix (TASK-0039 there) instead of re-deriving it. Reading weather stays public; sign-in only unlocks owner panels (precise location, sensors, admin).

The service is private to its owner. `OWNER_EMAILS` (SSM `/local-weather/prod/OWNER_EMAILS`, comma-separated; git-ignored `.env` locally) lists the only accounts allowed a session. The callback refuses any other verified Google account with `403` and sets no session cookies, and an empty list admits nobody. The owner's address is never committed: the repository is public (ADR-0021), and tests use `owner@example.com`. identity-service's service-wide `ALLOWED_EMAILS` is left alone so other clients are unaffected.

Runtime configuration follows movie-ranking-v2. The Lambda receives only `SSM_PARAMETER_PREFIX`, and `Settings` overlays every parameter under it with decryption. `BFF_STATE_SIGNING_KEY` and a non-empty `OWNER_EMAILS` are required in `prod`. GitHub secrets hold only the AWS deploy role ARNs.

- Governing PRD: [`PRD-0003: Owner Sign-In and Home Location Privacy`](../../product/accepted/prd-0003-owner-sign-in-and-home-location-privacy.md)
- Governing story: [`US-0007`](../../user_stories/accepted/us-0007-sign-in-as-the-owner-through-identity-service.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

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

Scenario: A non-owner account is refused
  Given OWNER_EMAILS lists only the owner
  When a different verified Google account completes the callback
  Then the API answers `403` as RFC 7807 Problem Details and sets no session cookies

Scenario: Mutations without CSRF token are rejected
  Given a signed-in session
  When a `POST` arrives without `X-CSRF-Token`
  Then the API answers `403` as RFC 7807 Problem Details
```

## Mutation Testing Scope
- Target module: `src/composition/auth_session.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Cookie codec: any session payload round-trips through seal/unseal; any tampered byte fails closed.

## Scope & Architectural Invariants
- Target Bounded Context: `composition` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 380
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Group D, PR #6, commit `6eda9af`. The Stateless Cookie BFF uses identity-client pinned at `685e496a`, and `OWNER_EMAILS` admits only the owner (403 otherwise; an empty list fails closed). `precision=exact` is owner-only, errors are RFC 7807, settings overlay from SSM, and the web client does single-flight refresh. pytest has 157 tests, mutmut killed 792 with 0 survivors, and Playwright passes 4/4. The prod SSM `BFF_STATE_SIGNING_KEY` and `OWNER_EMAILS` are created.
