---
id: 'TASK-0031'
title: "Publish dashboard read models as static JSON to S3 behind CloudFront after each collection"
status: Proposed
created: 2026-12-24
target_bc: ingestion
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0006
  - TASK-0011
  - TASK-0012
  - TASK-0043
governing_adrs:
  - ADR-0018
  - ADR-0024
  - ADR-0022
  - ADR-0019
governing_prds:
  - PRD-0004
governing_stories:
  - US-0031
mutation_scope:
  - src/ingestion/read_models.py
---

# TASK-0031: Publish dashboard read models as static JSON to S3 behind CloudFront after each collection

## Summary
At the end of each collector run, render `now.json`, `hourly.json`, `daily.json` and `alerts.json` (versioned schema, generated-at timestamp, source freshness) and write them to the site bucket under `/data/`, with short CloudFront TTLs and an invalidation of `/data/*`. The web app reads these first; API routes remain for owner and history views.

## Problem Statement & Context
This is the biggest lever in the composite strategy: public page views never wake Neon, and the dashboard loads from the edge in one request even during a database or Lambda cold start.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0031`](../../user_stories/accepted/us-0031-publish-dashboard-read-models-as-static-json-to-s3.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Collection publishes fresh read models
  Given a collector run that records a new K0S9 observation
  When the run finishes
  Then `/data/now.json` contains that observation and a `generated_at` within the last minute

Scenario: Public page load does not touch the database
  Given the dashboard is loaded anonymously
  When the page renders the hero, chart and alerts
  Then the request log shows no API call that opened a database session
```

## Mutation Testing Scope
- Target module: `src/ingestion/read_models.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Read-model rendering is deterministic: the same stored inputs always produce byte-identical JSON.

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes (verified 2026-12-25)
- **Permissions** (S3 `data/*` and the CloudFront invalidation) come from TASK-0043.
- **Ordering:** land this after the PRD-0010 gate (TASK-0041) so `/data/*.json` is never public. Its anonymous-load scenario becomes "loaded by a signed-in owner".
- **Location:** read models embed only the fixed town point (TASK-0039).
