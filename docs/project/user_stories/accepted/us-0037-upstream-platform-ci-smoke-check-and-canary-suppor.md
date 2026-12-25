---
id: '0037'
title: "Upstream platform-ci: smoke-check and canary support for sign-in-gated sites"
status: Accepted
created: 2026-12-24
persona: "Dev"
target_bc: "infra"
feature: "FEAT-PRIV-02"
governing_prd: "PRD-0010"
scenarios:
  - "Gated root passes when it redirects to the login route"
  - "Gated root fails when it serves the SPA anonymously"
---

# US-0037 — Upstream platform-ci: smoke-check and canary support for sign-in-gated sites

## Governing PRD
- [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)

## User Story

**As** Dev,
**I want** the deploy smoke check and the canary to recognise a sign-in-gated site as healthy,
**So that** putting the site behind sign-in neither fails every deploy nor passes by accident.

## Acceptance Criteria

```gherkin
Scenario: Gated root passes when it redirects to the login route
  Given a server whose `/` answers `302` to `/api/v1/auth/login?return_to=%2F`
  When `platform-ci smoke-check --base-url <url> --spa-expect-redirect /api/v1/auth/login` runs
  Then the `spa_html` check passes without requesting the redirect target
```

```gherkin
Scenario: Gated root fails when it serves the SPA anonymously
  Given a server whose `/` answers `200` HTML
  When the same command runs
  Then the check fails with `expected redirect to /api/v1/auth/login, got 200`, so a gate that silently disappears is caught
```
