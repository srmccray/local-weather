---
id: 'TASK-0039'
title: "Require a signed-in owner on every API route except sign-in and health"
status: Proposed
created: 2026-12-25
target_bc: composition
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 200
dependencies:
  - TASK-0038
governing_adrs:
  - ADR-0015
  - ADR-0021
governing_prds:
  - PRD-0010
governing_stories:
  - US-0039
mutation_scope:
  - src/composition/app.py
---

# TASK-0039: Require a signed-in owner on every API route except sign-in and health

## Summary
Apply `require_owner` to every `/api/v1/*` route except `/api/v1/auth/{login,callback,refresh,logout}`. `/healthz` stays public.
- **`/api/v1/location`:** it loses its anonymous variant and the `precision` parameter, and returns the precise location to the signed-in owner. Anonymous calls get the existing `401` Problem Details.
- **Read models:** any coordinates written into static read models (TASK-0031) use the fixed town point (48.09, -122.58), never a rounded house point. This replaces the current behaviour, where the public projection is the house rounded to 2 decimals (~1 km).
- **Generated files:** regenerate `web/openapi.json` and `schema.generated.ts`.
- **Docs:** update `docs/reference/api-endpoints.md` and `configure-the-home-location.md`.

## Problem Statement & Context
The edge gate (TASK-0036 and TASK-0041) protects only the CloudFront paths. The HTTP API's own `execute-api` URL is reachable directly, so the API must enforce the session itself: defence in depth.

Today `/api/v1/location` and `/api/v1/observations` are anonymous by design (ADR-0015 §3). That design ends with ADR-0025 (TASK-0038).

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0039`](../../user_stories/accepted/us-0039-require-a-signed-in-owner-on-every-api-route-excep.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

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

## Mutation Testing Scope
- Target module: `src/composition/app.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Every route in the OpenAPI document except the auth and health routes declares the owner security requirement (asserted over the generated schema).

## Scope & Architectural Invariants
- Target Bounded Context: `composition` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 200
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- Ship TASK-0039 with TASK-0040 and TASK-0041 in one PR group. On its own it would break the anonymous dashboard before the gate exists.
