---
id: '0041'
title: "Put weather.stephenmccray.com behind the sign-in gate"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "infra"
feature: "FEAT-PRIV-06"
governing_prd: "PRD-0010"
scenarios:
  - "Anonymous visitor cannot fetch the dashboard or read models"
  - "Signed-in owner loads the dashboard from the edge"
  - "Deploy smoke check passes against the gated site"
---

# US-0041 — Put weather.stephenmccray.com behind the sign-in gate

## Governing PRD
- [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)

## User Story

**As** Wren,
**I want** weather.stephenmccray.com to show nothing until I have signed in,
**So that** the dashboard is private while staying edge-fast.

## Acceptance Criteria

```gherkin
Scenario: Anonymous visitor cannot fetch the dashboard or read models
  Given the deployed gated stack
  When an anonymous client requests `/`, `/history` and `/data/now.json`
  Then it gets `302` to `/api/v1/auth/resume` for the pages and `401` for the JSON, and no response body contains weather data
```

```gherkin
Scenario: Signed-in owner loads the dashboard from the edge
  Given the owner has signed in
  When they load `/`
  Then the SPA and `/data/*` are served from CloudFront with an `x-cache` hit on the second load
```

```gherkin
Scenario: Deploy smoke check passes against the gated site
  Given a push to `main`
  When `deploy.yml` runs
  Then the live smoke check passes with `healthz` `db: ok` and `spa_html` redirecting to `/api/v1/auth/resume`, and the CDK template test asserts the gate is on every non-API behaviour
```
