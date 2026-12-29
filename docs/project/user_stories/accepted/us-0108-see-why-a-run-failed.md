---
id: '0108'
title: "See why a run failed"
status: Accepted
created: 2026-12-28
persona: "Dev"
target_bc: "ingestion"
feature: "FEAT-INGE-108"
governing_prd: "PRD-0017"
scenarios:
  - "A run that succeeded on retry shows as recovered"
---

# US-0108 — See why a run failed

## Governing PRD
- [`PRD-0017: Collection Fault Tolerance`](../../product/accepted/prd-0017-collection-fault-tolerance.md)

## User Story

**As** Dev,
**I want** each failed run classified with its status and attempts, and recovered runs marked,
**So that** I can tell a blip from a breaking change at a glance.

## Acceptance Criteria

```gherkin
Scenario: A run that succeeded on retry shows as recovered
  Given the NWS gridpoint answered 502 and then 200 in the last run
  When I open the coverage grid
  Then that hour shows nws-forecast as recovered
```
