---
id: ADR-0023
title: "Append-Only Raw Payloads and Forecast Vintages"
status: Accepted
domain: "Data"
date: '2026-12-24'
---

# ADR-0023: Append-Only Raw Payloads and Forecast Vintages

## Status
Accepted

## Context
Read models (now, rollups, verification) will change shape over time; provider data cannot be re-fetched for the past.

## Decision
1. Keep each raw provider response (compressed) with its fetch time, so read models can be rebuilt.
2. Forecasts are stored as immutable vintages keyed by issue time; latest-forecast views are queries, not overwrites.
3. Retention and lead-time pruning are set by ADR-0018.

## Consequences
- Enables forecast verification and painless schema evolution.
- Storage grows; bounded by pruning.
