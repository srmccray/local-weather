---
id: '0059'
title: "Render the \"Who forecasts my house best?\" card"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-59"
governing_prd: "PRD-0008"
scenarios:
  - "The card names the best source"
  - "Not enough data yet"
---

# US-0059 — Render the "Who forecasts my house best?" card

## Governing PRD
- [`PRD-0008: Forecast Verification`](../../product/accepted/prd-0008-forecast-verification.md)

## User Story

**As** Wren,
**I want** to render the "Who forecasts my house best?" card,
**So that** the answer is one glance on the dashboard.

## Acceptance Criteria

```gherkin
Scenario: The card names the best source
  Given a verification.json with ranked temperature rows
  When the dashboard renders
  Then the headline names the lowest MAE at 24 h with its bias in the owner's units


Scenario: Not enough data yet
  Given a verification.json with only pending rows from 12 days
  When the dashboard renders
  Then the card says scoring needs more data and shows 12 of about 90 days
```
