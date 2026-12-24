---
id: '0008'
title: "Hold home location in SSM and expose only a coarse public location"
status: Accepted
created: 2026-12-24
persona: "Wren"
target_bc: "core"
feature: "FEAT-CORE-08"
governing_prd: "PRD-0003"
scenarios:
  - "Public endpoints never return precise coordinates"
  - "Owner sees precise location"
---

# US-0008 — Hold home location in SSM and expose only a coarse public location

## Governing PRD
- [`PRD-0003: Owner Sign-In and Home Location Privacy`](../../product/accepted/prd-0003-owner-sign-in-and-home-location-privacy.md)

## User Story

**As** Wren,
**I want** hold home location in SSM and expose only a coarse public location,
**So that** owner-only panels (precise location, sensors, admin) behind the shared identity service.

## Acceptance Criteria

```gherkin
Scenario: Public endpoints never return precise coordinates
  Given HOME_LAT/HOME_LON set to a precise test location
  When an anonymous client calls `GET /api/v1/location`
  Then latitude and longitude are rounded to at most 2 decimals and the label is the town name

Scenario: Owner sees precise location
  Given a signed-in owner session
  When calling `GET /api/v1/location?precision=exact`
  Then the full configured coordinates are returned
```
