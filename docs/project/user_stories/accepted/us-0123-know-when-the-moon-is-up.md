---
id: '0123'
title: "Know when the moon is up"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "almanac"
feature: "FEAT-ALMA-123"
governing_prd: "PRD-0020"
scenarios:
  - "Moonrise and moonset match USNO"
---

# US-0123 — Know when the moon is up

## Governing PRD
- [`PRD-0020: Aurora and Stargazing`](../../product/accepted/prd-0020-aurora-and-stargazing.md)

## User Story

**As** Wren,
**I want** moonrise, moonset and astronomical twilight,
**So that** I know when the sky is truly dark.

## Acceptance Criteria

```gherkin
Scenario: Moonrise and moonset match USNO
  Given the USNO times for Greenbank on 2027-01-15
  When the almanac computes the moon times
  Then moonset and moonrise are within 5 minutes of USNO
```
