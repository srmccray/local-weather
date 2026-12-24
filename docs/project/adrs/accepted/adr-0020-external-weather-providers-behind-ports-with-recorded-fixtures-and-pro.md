---
id: ADR-0020
title: "External Weather Providers Behind Ports with Recorded Fixtures and Provider Etiquette"
status: Accepted
domain: "Integration"
date: '2026-12-24'
---

# ADR-0020: External Weather Providers Behind Ports with Recorded Fixtures and Provider Etiquette

## Status
Accepted

## Context
movie-ranking-v2 put TMDB behind a port with a deterministic fake (its ADR-0021). Tests that call live weather APIs are flaky and impolite.

## Decision
1. Each provider has a port, an `httpx` adapter and a fake that replays recorded JSON fixtures; tests never touch the network.
2. Adapters send a descriptive `User-Agent` (NWS requires one), honour cache headers, back off on 429/5xx, and record attribution.
3. Keys (AirNow, later PurpleAir) live in SSM; key-less providers are preferred.
4. Fixtures use town-level coordinates, never the home address (ADR-0021).

## Consequences
- Deterministic offline tests and dev mode.
- Fixtures must be refreshed when providers change shape.
