---
id: '0045'
title: "Slim the Lambda image so cold starts fit the collector and sign-in budgets"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "infra"
feature: "FEAT-HOST-45"
governing_prd: "PRD-0002"
scenarios:
  - "Cold start meets the budget"
  - "The image carries no build tooling or duplicate SDKs"
---

# US-0045 — Slim the Lambda image so cold starts fit the collector and sign-in budgets

## Governing PRD
- [`PRD-0002: Low-Cost Serverless Hosting at weather.stephenmccray.com`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)

## User Story

**As** Wren,
**I want** the function to start fast,
**So that** sign-in after PRD-0010 and the hourly collector are not dominated by a 14.5 s cold start.

## Acceptance Criteria

```gherkin
Scenario: Cold start meets the budget
  Given a freshly published version
  When the first `/healthz` request is made
  Then the `REPORT` line shows `Init Duration` under 3 s, and the platform-ci container smoke check still passes
```

```gherkin
Scenario: The image carries no build tooling or duplicate SDKs
  Given the built image
  When its installed packages are listed
  Then it contains no dev-group packages and no second copy of `boto3`/`botocore`, and is at least 40% smaller than 967 MB
```
