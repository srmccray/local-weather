---
id: 'TASK-0021'
title: "Render the tide curve with king-tide and coastal-flood flags"
status: Proposed
created: 2026-12-24
target_bc: web
target_release: M5
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0014
  - TASK-0013
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0006
governing_stories:
  - US-0021
mutation_scope:
  - web/src/coast/tideCurve.ts
---

# TASK-0021: Render the tide curve with king-tide and coastal-flood flags

## Summary
A 48-hour SVG tide curve for Greenbank with high/low labels, a now marker, observed surge overlay, and a flag when predicted height is in the top few percent for the year or a Coastal Flood alert is active.

## Problem Statement & Context
King tides plus low pressure and onshore wind cause shoreline flooding on Whidbey in winter.

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0021`](../../user_stories/accepted/us-0021-render-the-tide-curve-with-king-tide-and-coastal-f.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: King tide is flagged
  Given a predicted high in the top 2% of the year's highs
  When the coast card renders
  Then that high is labelled `King tide`

Scenario: Now marker sits on the curve
  Given the current time between a low and a high
  When the curve renders
  Then the marker shows the interpolated height and `rising`
```

## Mutation Testing Scope
- Target module: `web/src/coast/tideCurve.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Interpolated height stays between the bracketing extremes for any time between them.

## Scope & Architectural Invariants
- Target Bounded Context: `web` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
