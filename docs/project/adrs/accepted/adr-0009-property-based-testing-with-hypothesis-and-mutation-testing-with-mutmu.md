---
id: ADR-0009
title: "Property-Based Testing with Hypothesis and Mutation Testing with Mutmut"
status: Accepted
domain: "Quality"
date: '2026-12-24'
---

# ADR-0009: Property-Based Testing with Hypothesis and Mutation Testing with Mutmut

## Status
Accepted

## Context
The generated agent rules cite ADR-0009, and weather math (unit conversion, rollups across DST, tide interpolation, AQI categories) has large input spaces where example tests miss edges.

## Decision
1. Domain modules keep Hypothesis `@given(...)` property tests for their invariants (each task lists them).
2. Domain modules named in a task's Mutation Testing Scope reach an 80% `mutmut` kill score.
3. Infra is verified by CDK assertions instead.

## Consequences
- Catches unit, timezone and boundary regressions that example tests miss.
- Mutation runs are slow, so they run on a schedule through platform-ci `reusable-mutation.yml`.
