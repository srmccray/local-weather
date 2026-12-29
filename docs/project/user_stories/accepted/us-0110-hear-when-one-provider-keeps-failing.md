---
id: '0110'
title: "Hear when one provider keeps failing"
status: Accepted
created: 2026-12-28
persona: "Dev"
target_bc: "ingestion"
feature: "FEAT-INGE-110"
governing_prd: "PRD-0017"
scenarios:
  - "A third failure in a row raises one alarm"
---

# US-0110 — Hear when one provider keeps failing

## Governing PRD
- [`PRD-0017: Collection Fault Tolerance`](../../product/accepted/prd-0017-collection-fault-tolerance.md)

## User Story

**As** Dev,
**I want** one message when a provider fails three runs in a row, and one when it recovers,
**So that** a real outage is noticed and its end is known.

## Acceptance Criteria

```gherkin
Scenario: A third failure in a row raises one alarm
  Given nws-marine has failed two runs in a row
  When its third run fails with a 503
  Then one alarm names nws-marine, transient and 503
```
