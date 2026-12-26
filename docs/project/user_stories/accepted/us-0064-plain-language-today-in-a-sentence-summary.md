---
id: '0064'
title: "Plain-language \"today in a sentence\" summary"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "forecasts"
feature: "FEAT-WEB-64"
governing_prd: "PRD-0011"
scenarios:
  - "Rain onset leads the sentence"
  - "A warning always comes first"
---

# US-0064 — Plain-language "today in a sentence" summary

## Governing PRD
- [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)

## User Story

**As** Wren,
**I want** to plain-language "today in a sentence" summary,
**So that** the phone glance is faster and calmer, and the dashboard looks like this place.

## Acceptance Criteria

```gherkin
Scenario: Rain onset leads the sentence
  Given hourly fixtures with rain starting at 23:00 and gusts to 30 mph at 08:00
  When the read models publish
  Then the summary reads rain from about 11 PM, then gusts to 30 mph tomorrow morning

Scenario: A warning always comes first
  Given an active Gale Warning and rain this evening
  When the read models publish
  Then the first clause is the warning
```
