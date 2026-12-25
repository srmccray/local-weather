---
id: '0043'
title: "Provision the raw archive bucket and the collector's AWS permissions"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "infra"
feature: "FEAT-INGE-43"
governing_prd: "PRD-0004"
scenarios:
  - "Collector writes the raw payload to the archive bucket"
  - "Archived payloads move to Glacier Instant Retrieval after 90 days"
  - "Collector can publish read models but nothing else in the site bucket"
---

# US-0043 — Provision the raw archive bucket and the collector's AWS permissions

## Governing PRD
- [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)

## User Story

**As** Wren,
**I want** the deployed collector to have somewhere durable to archive raw payloads, and exactly the permissions it needs,
**So that** the first scheduled run does not fail on a read-only filesystem or a missing IAM grant.

## Acceptance Criteria

```gherkin
Scenario: Collector writes the raw payload to the archive bucket
  Given the synthesized `WeatherStack`
  When the template is inspected
  Then the function has `ARCHIVE_URL` pointing at the new bucket and a policy allowing put, get and list there, and the bucket blocks public access and enforces TLS
```

```gherkin
Scenario: Archived payloads move to Glacier Instant Retrieval after 90 days
  Given the archive bucket
  When its lifecycle configuration is inspected
  Then objects under `raw/` transition to `GLACIER_IR` after 90 days and are never expired
```

```gherkin
Scenario: Collector can publish read models but nothing else in the site bucket
  Given the function role policy
  When it is inspected
  Then it allows `s3:PutObject` only on `data/*` in the site bucket and `cloudfront:CreateInvalidation` only on this distribution, with no wildcard resources
```
