---
id: '0009'
title: Home Weather Station Ingestion
status: Idea
created: 2026-12-24
target_persona: Rowan
component: sensors
---

# PRD-0009 — Home Weather Station Ingestion

## Who this is for

- **Rowan**: plugging in a home station and seeing its readings preferred over public stations.

## What the person cannot do today

- No hardware chosen; public stations are 10+ km away.

## What good looks like

1. A signed ingest endpoint, canonical variable mapping, and source precedence that prefers fresh home readings.

## What this does not do

- Supporting every vendor.
- Exposing raw sensor data publicly by default.

## Checkable Outcomes

1. Home readings appear in the hero within 2 minutes of measurement.
2. When the station goes quiet for 15 minutes the hero falls back to public sources automatically.

## Linked User Stories

- None yet; stories are written when this PRD is accepted.

## Candidate Slices (filed into the backlog when this PRD is accepted)

- **SPIKE: Choose home weather station hardware and ingest protocol** (spike): Pick the station family and how readings reach the API, then write an ADR.
- **Accept local sensor readings with per-device tokens and source precedence** (task): `POST /api/v1/sensors/{device_id}/readings` authenticated by a hashed per-device token, mapping station fields to canonical variables, batching writes per the storage ADR, and a source-precedence rule so the hero prefers the home station when fresh and falls back to public stations.
