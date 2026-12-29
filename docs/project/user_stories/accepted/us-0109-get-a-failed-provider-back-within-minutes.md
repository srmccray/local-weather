---
id: '0109'
title: "Get a failed provider back within minutes"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "ingestion"
feature: "FEAT-INGE-109"
governing_prd: "PRD-0017"
scenarios:
  - "A failed provider is caught up at five past"
---

# US-0109 — Get a failed provider back within minutes

## Governing PRD
- [`PRD-0017: Collection Fault Tolerance`](../../product/accepted/prd-0017-collection-fault-tolerance.md)

## User Story

**As** Wren,
**I want** a provider that failed on the hour retried five minutes later,
**So that** the forecast and marine text are never an hour staler than they need to be.

## Acceptance Criteria

```gherkin
Scenario: A failed provider is caught up at five past
  Given nws-forecast failed at 16:00 and every other source succeeded
  When the catch-up runs at 16:05
  Then only nws-forecast is fetched
```
