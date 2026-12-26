---
id: '0054'
title: "Upstream platform-ci: revalidate named static files"
status: Accepted
created: 2026-12-25
persona: "Dev"
target_bc: "infra"
feature: "FEAT-HOST-54"
governing_prd: "PRD-0002"
scenarios:
  - "Named files revalidate"
  - "Default unchanged"
---

# US-0054 — Upstream platform-ci: revalidate named static files

## Governing PRD
- [`PRD-0002: Low-Cost Serverless Hosting at weather.stephenmccray.com`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)

## User Story

**As** Dev,
**I want** to upstream platform-ci: revalidate named static files,
**So that** unhashed static files can change without a rename.

## Acceptance Criteria

```gherkin
Scenario: Named files revalidate
  Given static-revalidate-paths "sw.js manifest.webmanifest icons/*"
  When the deploy job runs
  Then those files are uploaded with no-cache and every other file stays immutable


Scenario: Default unchanged
  Given no static-revalidate-paths
  When the deploy job runs
  Then the sync and index.html commands are identical to v0.5.0
```
