---
id: ADR-0015
title: "Owner Authentication via identity-service with a Stateless Cookie BFF"
status: Accepted
domain: "Security"
date: '2026-12-24'
---

# ADR-0015: Owner Authentication via identity-service with a Stateless Cookie BFF

## Status
Accepted

## Context
identity-service at `auth.stephenmccray.com` already serves movie-ranking-v2 with Google-only OIDC and a hardened BFF. Weather reading is public, but owner panels must be protected.

## Decision
1. Register `local-weather-web` in identity-service (`config/clients.local-weather.json`, `allowed_auth_methods: [google]`).
2. Reuse movie-ranking-v2's Stateless Cookie BFF (`/api/v1/auth/*`), `X-CSRF-Token` double-submit, single-flight refresh, offline JWT verification and `identity_client.testing` for blackbox tests.
3. Anonymous access is allowed for public read models; owner-only routes require a session.

## Consequences
- No credentials stored here.
- Depends on identity-service availability only for owner features.
