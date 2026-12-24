---
id: ADR-0022
title: "Canonical Units, Time and Provenance"
status: Accepted
domain: "Domain"
date: '2026-12-24'
---

# ADR-0022: Canonical Units, Time and Provenance

## Status
Accepted

## Context
Providers mix degF/degC, km/h/m/s/knots, local and UTC times, and missing-value conventions.

## Decision
1. Store SI units (degC, m/s, hPa, mm, m) and UTC `timestamptz`; convert to US units and `America/Los_Angeles` only at the edge.
2. Every stored value carries `source`, `station` or `model`, `kind` (`observed`, `forecast`, `modelled`) and a QC flag when given.
3. Missing stays `NULL`, never zero.
4. Local-day aggregation uses the home timezone and handles 23/25-hour DST days.

## Consequences
- Consistent maths across sources.
- Conversion lives in one place.
