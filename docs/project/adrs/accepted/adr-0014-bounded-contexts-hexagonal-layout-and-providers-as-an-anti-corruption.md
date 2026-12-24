---
id: ADR-0014
title: "Bounded Contexts, Hexagonal Layout and Providers as an Anti-Corruption Layer"
status: Accepted
domain: "Architecture"
date: '2026-12-24'
---

# ADR-0014: Bounded Contexts, Hexagonal Layout and Providers as an Anti-Corruption Layer

## Status
Accepted

## Context
Weather data arrives in many vendor shapes (GeoJSON-LD from NWS, arrays from Open-Meteo, CSV-like JSON from CO-OPS and ACIS). Leaking those shapes into the domain would couple every view to a vendor.

## Decision
1. Bounded contexts: `core`, `providers`, `ingestion`, `observations`, `forecasts`, `almanac`, `analytics`, `sensors`, `composition`.
2. Allowed dependencies (enforced by `platform-ci invariants`): core <- providers; core <- observations, forecasts, almanac; ingestion -> providers, observations, forecasts, almanac; analytics -> observations, forecasts, almanac; sensors -> observations; composition -> all.
3. Only `providers` knows vendor payloads; it emits canonical domain values (ADR-0022).
4. Identity is an external context reached only through `identity-client` from `composition`.

## Consequences
- Swapping or adding a provider touches one context.
- A few mapping layers to maintain.
