---
id: 'TASK-0104'
title: "Drive Tideline from the sea"
status: Complete
prs: ["#94"]
created: 2026-12-28
target_bc: web
target_release: M15
slice_type: feat
persona: "Wren"
expected_lines: 180
dependencies:
  - TASK-0101
governing_adrs:
  - ADR-0032
  - ADR-0031
  - ADR-0003
governing_prds:
  - PRD-0022
governing_stories:
  - US-0104
mutation_scope: []
---

# TASK-0104: Drive Tideline from the sea

## Summary
Tideline from the sea state (ADR-0032 §5):

- **`waveShape(waveHeightM, windMs)` (pure),** in `coast/tideLevel.ts`:
  - The amplitude runs from 3 (flat calm) to 9 (2 m or more of sea).
  - The front layer's drift runs from 40 s (calm) to 16 s (15 m/s or more).
  - Missing data gives today's values.
- **Inputs.** The amplitude comes from `marine.json`'s current wave height, and the drift from `now.json`'s wind.
- **Applied** by the path's amplitude and an `animation-duration` custom property, still transform-only.

**Docs:** the web-frontend row and the how-to "Choose a backdrop".

## Problem Statement & Context
The waves look the same on a flat calm and in a gale (SPIKE-0100).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: the amplitude and drift at their bounds, and with missing data; the property that both stay within range.
- Playwright:
  - The front path's height differs between a calm and a rough marine fixture.
  - The custom property changes with the wind.
  - There are no animations under reduced motion.

## Acceptance Criteria

```gherkin
Scenario: Rough water raises the waves
  Given the Tideline backdrop and marine.json with a 1.8 m sea
  When the page loads
  Then the waves are taller than on a 0.1 m sea
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest across their whole input grid.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 180 lines.
- No new dependencies (ADR-0016). No new CSP origin, image or inline style attribute (TASK-0053).
- Motion is transform and opacity only (the motion lint), under ADR-0031 §7, and within TASK-0073's lab budget.
- No text sits on the backdrop without a plate or a card (ADR-0031 §3).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0100](../complete/0100-spike-evaluate-the-backdrops-and-choose-the-fixes.md) and [ADR-0032](../../adrs/accepted/adr-0032-visible-backdrops.md).

## Completion Evidence (2026-12-28)

Shipped in #94 (`feat(web): drive Tideline from the sea`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for `waveShape`: amplitude 3 to 9 over 0 to 2 m waves, drift 40 s down to 16 s over 0 to 15 m/s wind, and calm when either is missing. Playwright for the wave paths and drift changing with the sea state, and the waves rising 12 vh with the tide.
