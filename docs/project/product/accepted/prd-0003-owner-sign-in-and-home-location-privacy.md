---
id: '0003'
title: Owner Sign-In and Home Location Privacy
status: Accepted
created: 2026-12-24
target_persona: Wren
component: composition
---

# PRD-0003 — Owner Sign-In and Home Location Privacy

## Who this is for

- **Wren**: owner-only panels (precise location, sensors, admin) behind the shared identity service.
- **Guest**: family and neighbours can read the weather without an account.

## What the person cannot do today

- The repository and docs site are public, but provider lookups need the home coordinates.

## What good looks like

1. Google-only sign-in through `identity-service` via a Stateless Cookie BFF copied from movie-ranking-v2 (ADR-0015).
2. Precise home coordinates live only in SSM; public responses expose a rounded, town-level location (ADR-0021).

## What this does not do

- Multi-user accounts or sharing controls.
- Hiding that the dashboard is for Greenbank, WA.

## Checkable Outcomes

1. No tracked file, log line or public response contains the precise home coordinates or street address.
2. The owner signs in with Google in under 10 seconds; guests need no account.

## Linked User Stories

- [`US-0035`: Register the weather app with the shared identity service](../../user_stories/accepted/us-0035-register-the-weather-app-with-the-shared-identity.md)
- [`US-0007`: Sign in as the owner through identity-service](../../user_stories/accepted/us-0007-sign-in-as-the-owner-through-identity-service.md)
- [`US-0042`: Check the street address in the CI location-leak step](../../user_stories/accepted/us-0042-check-the-street-address-in-the-ci-location-leak-s.md)
- [`US-0008`: Hold home location in SSM and expose only a coarse public location](../../user_stories/accepted/us-0008-hold-home-location-in-ssm-and-expose-only-a-coarse.md)

## Implementing Backlog Tasks

- [`TASK-0035`: Register the local-weather-web OIDC client in identity-service](../../backlog/complete/0035-register-the-local-weather-web-oidc-client-in-identity-servi.md)
- [`TASK-0007`: Add Stateless Cookie BFF sign-in routes using identity-client](../../backlog/complete/0007-add-stateless-cookie-bff-sign-in-routes-using-identity-clien.md)
- [`TASK-0008`: Hold home location in SSM and expose only a coarse public location](../../backlog/complete/0008-hold-home-location-in-ssm-and-expose-only-a-coarse-public-lo.md)
- [`TASK-0042`: Check the home street address in the CI location-leak step](../../backlog/complete/0042-check-the-home-street-address-in-the-ci-location-l.md)
