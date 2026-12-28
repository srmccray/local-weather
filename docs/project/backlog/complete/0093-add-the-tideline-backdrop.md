---
id: 'TASK-0093'
title: "Add the Tideline backdrop"
status: Complete
prs: ["#88"]
created: 2026-12-28
target_bc: web
target_release: M13
slice_type: feat
persona: "Quinn"
expected_lines: 280
dependencies:
  - TASK-0091
governing_adrs:
  - ADR-0031
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0014
governing_stories:
  - US-0093
mutation_scope: []
---

# TASK-0093: Add the Tideline backdrop

## Summary
The Tideline theme (ADR-0031 §6):

- **`lib/tideLevel.ts` (pure).** `levelNow(extremes, latest, now)` returns the predicted height now: cosine interpolation between the surrounding extremes, or the latest observed level when it is fresh. `normalised(level, dayRange)` maps it to 0..1.
- **Theme.** Three SVG wave paths in the bottom 18 vh. The baseline is applied as `translateY` from the normalised level, and the paths drift by `translateX` over 40–90 s.
- **Picker.** The Tideline swatch becomes live.

**Docs:** the web-frontend row and the how-to section.

## Problem Statement & Context
Only the hero carries a living sky (TASK-0063), and the page behind the cards is flat (PRD-0014).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: interpolation at extremes and midpoints, a fresh observation winning, and clamping to the day's range.
- Playwright: the Tideline backdrop at a fixture high and low (the baseline transform differs), axe in both themes, and no animations under reduced motion.

## Acceptance Criteria

```gherkin
Scenario: The Tideline backdrop follows the tide
  Given the Tideline backdrop and tides.json with a high at 3.2 m and a low at 0.4 m
  When the predicted height is the high
  Then the wave baseline is at the top of its range
  And at the low it is at the bottom
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 280 lines.
- No new dependencies (ADR-0016). No new CSP origin or image (TASK-0053).
- Motion is transform and opacity only (the motion lint), and stays within TASK-0073's lab budget.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0090](../complete/0090-spike-choose-the-backdrop-themes-and-drop-or-build-radar-glow.md) and ADR-0031.

## Completion Evidence (2026-12-28)

Shipped in #88 (`feat(web): add the Tideline backdrop`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for the level (a fresh observation, else interpolation), normalising and the wave path. Playwright for the level at a fixture high and low, axe in both themes, and no wave animations under reduced motion.
