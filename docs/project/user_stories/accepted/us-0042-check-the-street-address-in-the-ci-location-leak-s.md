---
id: '0042'
title: "Check the street address in the CI location-leak step"
status: Accepted
created: 2026-12-24
persona: "Dev"
target_bc: "core"
feature: "FEAT-PRIV-07"
governing_prd: "PRD-0003"
scenarios:
  - "CI fails when a tracked file contains the home street address"
---

# US-0042 — Check the street address in the CI location-leak step

## Governing PRD
- [`PRD-0003: Owner Sign-In and Home Location Privacy`](../../product/accepted/prd-0003-owner-sign-in-and-home-location-privacy.md)

## User Story

**As** Dev,
**I want** the CI leak check to look for the home street address, not just the coordinates,
**So that** a pasted address is caught even when the pre-push hook was skipped.

## Acceptance Criteria

```gherkin
Scenario: CI fails when a tracked file contains the home street address
  Given the `HOME_ADDRESS` secret is set
  When a PR adds a file containing that address in any letter case
  Then the "Check precise home location is absent" step fails and names the file
```
