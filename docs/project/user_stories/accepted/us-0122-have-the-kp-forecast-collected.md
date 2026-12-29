---
id: '0122'
title: "Have the Kp forecast collected"
status: Accepted
created: 2026-12-28
persona: "Dev"
target_bc: "ingestion"
feature: "FEAT-INGE-122"
governing_prd: "PRD-0020"
scenarios:
  - "The Kp forecast is stored"
---

# US-0122 — Have the Kp forecast collected

## Governing PRD
- [`PRD-0020: Aurora and Stargazing`](../../product/accepted/prd-0020-aurora-and-stargazing.md)

## User Story

**As** Dev,
**I want** the SWPC Kp forecast collected every 3 hours,
**So that** the site can watch for aurora without a new service.

## Acceptance Criteria

```gherkin
Scenario: The Kp forecast is stored
  Given the recorded SWPC Kp forecast
  When the collector runs and the Kp source is due
  Then each 3-hour period is stored with its Kp and kind
  And the source is not fetched again for 3 hours
```
