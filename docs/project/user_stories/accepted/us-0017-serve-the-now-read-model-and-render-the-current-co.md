---
id: '0017'
title: "Serve the Now read model and render the current-conditions hero"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-17"
governing_prd: "PRD-0005"
scenarios:
  - "Hero shows the latest observation with provenance"
  - "Stale data is flagged"
---

# US-0017 — Serve the Now read model and render the current-conditions hero

## Governing PRD
- [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)

## User Story

**As** Wren,
**I want** serve the Now read model and render the current-conditions hero,
**So that** a phone-first glance at what it is like outside and what is coming in the next two days.

## Acceptance Criteria

```gherkin
Scenario: Hero shows the latest observation with provenance
  Given an observation recorded 12 minutes ago from `K0S9`
  When the owner opens `/`
  Then the hero shows the temperature in degF and the chip reads `12 min ago · Port Townsend`

Scenario: Stale data is flagged
  Given the newest observation is 3 hours old
  When the dashboard renders
  Then the freshness chip uses the warning style and announces `stale` to screen readers
```
