---
id: 'TASK-0091'
title: "Add the backdrop layer, picker and Live sky theme"
status: Complete
prs: ["#88"]
created: 2026-12-28
target_bc: web
target_release: M13
slice_type: feat
persona: "Wren"
expected_lines: 320
dependencies: []
governing_adrs:
  - ADR-0031
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0014
governing_stories:
  - US-0091
mutation_scope: []
---

# TASK-0091: Add the backdrop layer, picker and Live sky theme

## Summary
Backdrop layer and picker (ADR-0031 §1 to §4, §7):

- **`AmbientBackdrop` and `useBackdrop`.**
  - `useBackdrop` keeps the choice in `localStorage` (`lw_backdrop`), defaulting to `minimal` on first visit and under `prefers-reduced-data: reduce`.
  - The layer is fixed and `aria-hidden`, and sits behind `#main`.
- **Picker.** A radio group of swatches in the profile menu, beside units and theme: Live sky, Seasons and Tideline (until their tasks, those two show as coming soon), and Minimal.
- **Text plates.** Section titles, the nav, the header and the footer on a page-coloured plate.
- **Live sky.** Three auras coloured by `sunStops` and `tint` from `lib/sky.ts`, drifting by `translate`, at most 0.35 (dark) or 0.25 (light) opacity, and paused while the tab is hidden.

**Docs:** a web-frontend row, and the how-to "Choose a backdrop".

## Problem Statement & Context
Only the hero carries a living sky (TASK-0063), and the page behind the cards is flat (PRD-0014).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: the stored choice, the defaults (first visit and reduced data), and an invalid stored value falling back to Minimal.
- Playwright:
  - picking Live sky survives a reload
  - axe in day and night with each backdrop
  - `document.getAnimations()` is empty under reduced motion
  - the lab budget is unchanged

## Acceptance Criteria

```gherkin
Scenario: Choose a backdrop
  Given a first visit to the dashboard
  Then the Minimal backdrop is shown
  When Wren picks Live sky in the profile menu and reloads
  Then the Live sky backdrop is shown
  And under reduced motion document.getAnimations() is empty
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 320 lines.
- No new dependencies (ADR-0016). No new CSP origin or image (TASK-0053).
- Motion is transform and opacity only (the motion lint), and stays within TASK-0073's lab budget.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0090](../complete/0090-spike-choose-the-backdrop-themes-and-drop-or-build-radar-glow.md) and ADR-0031.

## Completion Evidence (2026-12-28)

Shipped in #88 (`feat(web): add the backdrop layer, picker and Live sky theme`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for the stored choice. Playwright for Live sky surviving a reload, axe in both themes with the text plates, no aura animations under reduced motion, and pausing while hidden.
- **Deviation.** The picker lists only built themes, so Seasons and Tideline joined in their own commits rather than appearing as "coming soon".
