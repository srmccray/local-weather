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

- [`US-0030`: Accept local sensor readings with per-device tokens and source precedence](../../user_stories/accepted/us-0030-accept-local-sensor-readings-with-per-device-token.md)

## Implementing Backlog Tasks

- [`SPIKE-0029`: Choose home weather station hardware and ingest protocol](../../backlog/proposed/0029-spike-choose-home-weather-station-hardware-and-ingest-protocol.md)
- [`TASK-0030`: Accept local sensor readings with per-device tokens and source precedence](../../backlog/proposed/0030-accept-local-sensor-readings-with-per-device-tokens-and-sour.md)
