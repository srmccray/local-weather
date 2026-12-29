---
id: 'TASK-0105'
title: "Put stars and falling weather in the Live sky"
status: Complete
prs: ["#94"]
created: 2026-12-28
target_bc: web
target_release: M15
slice_type: feat
persona: "Wren"
expected_lines: 240
dependencies:
  - TASK-0101
governing_adrs:
  - ADR-0032
  - ADR-0031
  - ADR-0003
governing_prds:
  - PRD-0022
governing_stories:
  - US-0105
mutation_scope: []
---

# TASK-0105: Put stars and falling weather in the Live sky

## Summary
Live sky detail (ADR-0032 §6):

- **Stars.** At night (the sky phase is `night`) with cloud cover under 50 %: about 40 fixed points in the top half, in one SVG, their opacity scaled by the clear fraction. They twinkle by opacity under `prefers-reduced-motion: no-preference`.
- **Falling weather.** While rain or snow falls (the `heroConditions` precipitation): about 24 streaks or flakes drifting down by transform, rain fast and steep, snow slow. They are absent under reduced motion and paused while hidden.
- **No lightning.**

**Docs:** the web-frontend row and the how-to "Choose a backdrop".

## Problem Statement & Context
Live sky shows no stars on a clear night and no rain while it rains (PRD-0022, SPIKE-0100).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: the star count and opacity from cover and phase, and the falling layer from the conditions.
- Playwright:
  - Stars on a clear-night fixture, and none by day or under overcast.
  - Rain streaks on the rain fixture, and none on the clear one.
  - No animations under reduced motion.
  - The `pwa` lab budget holds with Live sky on the rain fixture.

## Acceptance Criteria

```gherkin
Scenario: A clear night shows stars
  Given the Live sky backdrop at night with 10 % cloud
  When the page loads
  Then stars show in the top half of the page
  And under reduced motion they do not twinkle
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest across their whole input grid.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 240 lines.
- No new dependencies (ADR-0016). No new CSP origin, image or inline style attribute (TASK-0053).
- Motion is transform and opacity only (the motion lint), under ADR-0031 §7, and within TASK-0073's lab budget.
- No text sits on the backdrop without a plate or a card (ADR-0031 §3).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0100](../complete/0100-spike-evaluate-the-backdrops-and-choose-the-fixes.md) and [ADR-0032](../../adrs/accepted/adr-0032-visible-backdrops.md).

## Completion Evidence (2026-12-28)

Shipped in #94 (`feat(web): put stars and falling weather in the Live sky`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for `starOpacity` (night only, under 50 % cloud) and `falling`. Playwright `sky-detail.spec.ts` for stars on a clear night, rain and snow drops for the hero conditions, and none under reduced motion.
- **Lab budget.** With Live sky in rain: LCP about 1.1 s, CLS 0.02, and no long task over 63 ms.
