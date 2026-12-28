---
id: 'TASK-0092'
title: "Add the Seasons backdrop"
status: Complete
prs: ["#88"]
created: 2026-12-28
target_bc: web
target_release: M13
slice_type: feat
persona: "Quinn"
expected_lines: 220
dependencies:
  - TASK-0091
governing_adrs:
  - ADR-0031
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0014
governing_stories:
  - US-0092
mutation_scope: []
---

# TASK-0092: Add the Seasons backdrop

## Summary
The Seasons theme (ADR-0031 §5):

- **Anchor tokens.** Four in `tokens.css`: winter slate (Dec 21), spring green (Mar 20), summer gold (Jun 21) and autumn rust (Sep 22).
- **`lib/seasons.ts` (pure).** `seasonColour(dayOfYear)` mixes the two surrounding anchors in LCH. It is blended 30 % toward the sun phase's stops.
- **Theme.** It reuses Live sky's aura layer with the seasonal colours, and the picker's Seasons swatch becomes live.

**Docs:** the web-frontend row and the how-to section.

## Problem Statement & Context
Only the hero carries a living sky (TASK-0063), and the page behind the cards is flat (PRD-0014).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: anchors on their days, monotonic mixing between anchors, wrap-around at the year's end, and the sun blend.
- Playwright: the Seasons backdrop with axe in both themes. The tokens test covers the anchors.

## Acceptance Criteria

```gherkin
Scenario: The Seasons backdrop follows the calendar
  Given the Seasons backdrop on June 21
  Then its auras use the summer gold anchor
  And on November 5 they lie between autumn rust and winter slate
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 220 lines.
- No new dependencies (ADR-0016). No new CSP origin or image (TASK-0053).
- Motion is transform and opacity only (the motion lint), and stays within TASK-0073's lab budget.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0090](../complete/0090-spike-choose-the-backdrop-themes-and-drop-or-build-radar-glow.md) and ADR-0031.

## Completion Evidence (2026-12-28)

Shipped in #88 (`feat(web): add the Seasons backdrop`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for each anchor, the year wrap, the 30 % sun blend, and the `--season-*` tokens matching. Playwright for axe in both themes and surviving a reload.
