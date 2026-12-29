---
id: '0125'
title: "See tonight's sky at a glance"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-125"
governing_prd: "PRD-0020"
scenarios:
  - "The Sky card says aurora is possible"
---

# US-0125 — See tonight's sky at a glance

## Governing PRD
- [`PRD-0020: Aurora and Stargazing`](../../product/accepted/prd-0020-aurora-and-stargazing.md)

## User Story

**As** Wren,
**I want** aurora and stargazing lines in the Sky card,
**So that** I see them without looking anything up.

## Acceptance Criteria

```gherkin
Scenario: The Sky card says aurora is possible
  Given a Kp forecast of 6.33 after dusk and clear skies
  When I open the dashboard
  Then the Sky card says "Aurora possible tonight"
  And with Kp 4 it says nothing about aurora
```
