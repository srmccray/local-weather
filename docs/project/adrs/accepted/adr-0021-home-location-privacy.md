---
id: ADR-0021
title: "Home Location Privacy"
status: Accepted
domain: "Security"
date: '2026-12-24'
---

# ADR-0021: Home Location Privacy

## Status
Accepted

## Context
`srmccray/local-weather` and its GitHub Pages docs are public. The dashboard needs precise coordinates for provider lookups and future sensors.

## Decision
1. Precise home latitude, longitude and elevation live only in SSM (`/local-weather/prod/HOME_*`) and local `.env` files that are git-ignored.
2. Specs, docs, fixtures and tests use `Greenbank, WA 98253` and town-level coordinates (about 48.09, -122.58).
3. Public endpoints return coordinates rounded to 2 decimals; exact values are owner-only.
4. Logs never include precise coordinates; a tracked-file guard fails CI if they appear.

## Consequences
- Protects the household's privacy.
- Contributors need an `.env` with a test location.
