---
id: 'TASK-0039'
title: "Require a signed-in owner on every API route except sign-in and health"
status: Complete
prs: ["#29"]
created: 2026-12-25
target_bc: composition
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 220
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
  - src/core/location.py
---

# TASK-0039: Require a signed-in owner on every API route except sign-in and health

## Summary
Apply `require_owner` to every `/api/v1/*` route except the five sign-in control routes: `/api/v1/auth/{login,callback,refresh,logout,resume}`.
- `/api/v1/auth/me` already requires the owner.
- `/healthz` stays public. It carries no weather data and is the platform-ci smoke and canary contract.

**Router**
- Mount `location`, `observations` and `freshness` on one `APIRouter(prefix="/api/v1", dependencies=[Depends(require_owner)])`. A future route then can't forget the guard.
- Declare an OpenAPI security scheme so the schema shows which routes need the owner. The scheme is `APIKeyCookie`, named after the access cookie. Have `require_owner` depend on it, or add `openapi_extra`, whichever FastAPI makes simplest.

**`/api/v1/location`**
- Drop the anonymous variant and the `precision` query parameter.
- Always return the configured home point to the owner, with `precision: "exact"` and `elevation_m`.
- Keep `label: "Greenbank, WA"`.

**`core/location.py`**
- Replace `public_projection` (house rounded to 2 decimals, ~1 km) with `TOWN_POINT`, the fixed town point (48.09, -122.58).
- Anything written to static read models (TASK-0031) uses `TOWN_POINT`, never a function of the house point.
- Update `tests/test_location_properties.py` and `tests/test_location_bdd.py` to match.
- Remove the `precision=exact` steps from `tests/test_owner_sign_in_bdd.py` and fold them into the new feature.

**Generated client**
- Regenerate `web/openapi.json`. The generated TS lives under `web/src/api/dist/` and is git-ignored.
- The web code that called `/api/v1/location?precision=…` (if any) drops the parameter.

**Docs**
- `docs/reference/api-endpoints.md` gets an auth column per route.
- `docs/how-to/configure-the-home-location.md` drops "public projection" and adds "owner-only exact point; read models use the town point".

## Problem Statement & Context
The edge gate (TASK-0041) protects only the CloudFront paths. The HTTP API's `execute-api` URL is reachable directly, so the API enforces the session itself: defence in depth.

Today `location`, `observations` and `freshness` are anonymous by design (ADR-0015 §3). ADR-0026 (TASK-0038) ends that.

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0039`](../../user_stories/accepted/us-0039-require-a-signed-in-owner-on-every-api-route-excep.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes are verified strictly through the public HTTP routes and the generated OpenAPI document (ADR-0003).
2. All unit, BDD (`pytest-bdd`) and property tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Anonymous API calls are refused without touching the database
  Given no session cookies and an app whose database URL points at an unreachable server
  When `GET /api/v1/observations?station=K0S9`, `GET /api/v1/location` and `GET /api/v1/freshness` are called
  Then each answers `401` Problem Details
```

```gherkin
Scenario: A signed-in non-owner is refused
  Given a valid access token for an account that is not in `OWNER_EMAILS`
  When `GET /api/v1/observations?station=K0S9` is called
  Then it answers `403` Problem Details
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
- Target module: `src/core/location.py`, which is already in `only_mutate`. Keep it at >=80% under Mutmut (ADR-0009).
- `composition/app.py` is wiring, so the BDD scenarios and the OpenAPI property cover it instead of mutation.

## Hypothesis Invariant Properties
- Every operation in the generated OpenAPI document declares the owner security requirement, except `/healthz` and the five auth control routes. This is asserted over all paths in `app.openapi()`.
- `TOWN_POINT` is independent of the configured home: for any generated home location, the read-model location equals (48.09, -122.58).

## Scope & Architectural Invariants
- Target bounded context: `composition`. The `core/location.py` change is the only one outside it.
- estimated_lines: 220.
- Touched source files stay strictly under 500 lines (ADR-0002).
- Ships with TASK-0038, TASK-0040 and TASK-0041 in one Group P PR. On its own it would break the anonymous shell before the gate exists.

## Completion Evidence (2026-12-25)

Merged in #29 (`feat(task-0039)`).

- **Prod:** `GET /api/v1/freshness` without a session answers `401`, and `/healthz` stays `200`.
- **OpenAPI:** the property test confirms every operation except `/healthz` and the five sign-in control routes declares `ownerSession`.
- **Location:** `/api/v1/location` is owner-only with `precision: exact`. Read models use `core.location.TOWN_POINT`.
