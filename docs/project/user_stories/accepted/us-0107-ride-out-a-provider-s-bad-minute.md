---
id: '0107'
title: "Ride out a provider's bad minute"
status: Accepted
created: 2026-12-28
persona: "Dev"
target_bc: "providers"
feature: "FEAT-PROV-107"
governing_prd: "PRD-0017"
scenarios:
  - "A transient 502 is retried within the run"
---

# US-0107 — Ride out a provider's bad minute

## Governing PRD
- [`PRD-0017: Collection Fault Tolerance`](../../product/accepted/prd-0017-collection-fault-tolerance.md)

## User Story

**As** Dev,
**I want** a transient provider error retried within the run,
**So that** a 502 costs nothing.

## Acceptance Criteria

```gherkin
Scenario: A transient 502 is retried within the run
  Given the NWS gridpoint answers 502 once and then 200
  When the collector runs
  Then the nws-forecast run succeeded
  And no failed run is recorded
```
