---
id: 'TASK-0113'
title: "Fit the menu controls and preview the backdrops"
status: Complete
prs: ["#101"]
created: 2026-12-28
target_bc: web
target_release: M17
slice_type: feat
persona: "Wren"
expected_lines: 260
dependencies:
  - TASK-0112
governing_adrs:
  - ADR-0034
  - ADR-0032
  - ADR-0003
governing_prds:
  - PRD-0018
governing_stories:
  - US-0113
mutation_scope: []
---

# TASK-0113: Fit the menu controls and preview the backdrops

## Summary
Controls that fit (ADR-0034 §2, §3):

- **Segmented controls.** Units and Theme get equal-width segments and labels that do not wrap.
  - Each row is a size container.
  - An em-based container query moves the control under its label at full width.
  - A narrower one turns it into a vertical choice list with a check on the pressed choice.
  - The controls stay buttons with `aria-pressed`.
- **Backdrop tiles.** Four tiles, two by two, falling to one column in a narrow container.
  - Each tile is a button with `aria-pressed`, its label below a thumbnail.
  - The thumbnails are drawn with the backdrop's own tokens: the Live sky gradient, the Seasons hills, the Tideline waves, and a plain page for Minimal.
  - They are static, with no animation.
- **A measurement guard.** `e2e/menu-fit.spec.ts` opens the menu at 320, 412 and 1280 px, in both themes, at 100 % and 200 % root text. It asserts that no group overflows, no group's buttons split across lines (except in the list form, where that is the design) and no label wraps or clips.

**Docs:** the how-to "Choose a backdrop" describes the tiles.

## Problem Statement & Context
Backdrop overflows by 14–16 px at 100 % text, Theme and Backdrop by up to 123 and 328 px at 200 %, and "Live sky" wraps everywhere (SPIKE-0111).

## Definition of Done (Blackbox Frontdoor TDD)
- Playwright: the measurement guard over the whole grid (3 widths × 2 themes × 2 text sizes); axe passes in both themes with the tiles; choosing a tile still changes the backdrop and survives a reload.
- Vitest: the tiles render one per backdrop with the pressed state.

## Acceptance Criteria

```gherkin
Scenario: No control wraps or clips
  Given a 320 px screen with text at 200 %
  When I open the profile menu
  Then no control overflows, clips or wraps its labels
  And each backdrop choice shows a preview of that backdrop
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the fit is measured in Playwright across the whole grid.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 260 lines.
- No new dependencies (ADR-0016); thumbnails are CSS, not images.
- Contrast: tile labels and the pressed state meet WCAG AA in both themes.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0111](../complete/0111-spike-how-other-apps-lay-out-account-and-settings-menus.md) §Findings, and [ADR-0034](../../adrs/accepted/adr-0034-grouped-profile-menu-and-phone-sheet.md).

## Completion Evidence (2026-12-28)

Shipped in #101 (`feat(web): fit the menu controls and preview the backdrops`). Deployed by the main-branch pipeline on 2026-12-28.

- **Controls.** Each row is a size container with em queries, the segments have equal columns, and the backdrops are CSS preview tiles.
- **Tests.** `e2e/menu-fit.spec.ts` checks 320, 412 and 1280 px, both themes, at 100 % and 200 % text. All 12 cases fail on the old menu and pass now.
