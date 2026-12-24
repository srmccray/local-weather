---
id: '0006'
title: "Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "infra"
feature: "FEAT-INFR-06"
governing_prd: "PRD-0002"
scenarios:
  - "Stack synthesizes with standard outputs and the schedule"
  - "Live smoke check passes after first deploy"
---

# US-0006 — Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com

## Governing PRD
- [`PRD-0002: Low-Cost Serverless Hosting at weather.stephenmccray.com`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)

## User Story

**As** Wren,
**I want** compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com,
**So that** a dashboard that is always reachable at `weather.stephenmccray.com` and keeps collecting data without a server to babysit.

## Acceptance Criteria

```gherkin
Scenario: Stack synthesizes with standard outputs and the schedule
  Given `infra/` with the pinned platform-cdk SHA
  When running `npm --prefix infra test`
  Then the template contains the CloudFront alias `weather.stephenmccray.com`, one Scheduler schedule, and the standard output keys

Scenario: Live smoke check passes after first deploy
  Given the first-deploy runbook completed and `ENABLE_SMOKE_CHECK=true`
  When `deploy.yml` runs on `main`
  Then `platform-ci smoke-check --base-url https://weather.stephenmccray.com` reports `/healthz` 200
```
