---
id: 'TASK-0101'
title: "Make every backdrop visible"
status: Complete
prs: ["#94"]
created: 2026-12-28
target_bc: web
target_release: M15
slice_type: feat
persona: "Quinn"
expected_lines: 320
dependencies:
  - SPIKE-0100
governing_adrs:
  - ADR-0032
  - ADR-0031
  - ADR-0003
governing_prds:
  - PRD-0022
governing_stories:
  - US-0101
mutation_scope: []
---

# TASK-0101: Make every backdrop visible

## Summary
The core fix (ADR-0032 §1, §2, §5 in part, §7):

- **`lib/backdropPalette.ts` (pure).** `backdropStops(sky)` returns stops at least 0.07 in lightness from each theme's page, with chroma raised 1.5× (floor 0.03, cap 0.12).
- **Live sky.** A full-height vertical gradient from those stops, fading to the page at the foot. The auras stay as highlights at 0.35 (light) and 0.45 (dark).
- **Seasons.** The same gradient, from its season-leaned stops.
- **Tideline.** Waves in the bottom 40 vh at opacities of 0.4, 0.5 and 0.6, travelling 12 vh.
- **The visibility check.** `e2e/backdrop-visible.spec.ts` screenshots each backdrop and Minimal, decodes both in a blank page (canvas, no new dependency), and asserts that at least 10 % of pixels differ by more than 0.02 in OKLab. It runs in both themes, at 412 and 1280 px.
- **The perf spec** logs its layout-shift sources, so the next CLS failure names its cause (SPIKE-0100).

**Docs:** the web-frontend row and the how-to "Choose a backdrop".

## Problem Statement & Context
Live sky changes 0–1 % of the screen, and Seasons and Tideline 2–10 %, against Minimal (SPIKE-0100).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: across every phase, theme and condition (clear, overcast, rain, snow, fog) and four season dates, every stop meets the lightness floor and the chroma floor and cap.
- Playwright: the visibility check for all three backdrops, in both themes, at both sizes, on the overcast-day and night fixtures. The Group T specs still pass.

## Acceptance Criteria

```gherkin
Scenario: Every backdrop can be seen
  Given the overcast-day fixtures in the light theme on a phone
  When I choose the Live sky backdrop
  Then at least 10 % of the screen differs visibly from Minimal
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest across their whole input grid.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 320 lines.
- No new dependencies (ADR-0016). No new CSP origin, image or inline style attribute (TASK-0053).
- Motion is transform and opacity only (the motion lint), under ADR-0031 §7, and within TASK-0073's lab budget.
- No text sits on the backdrop without a plate or a card (ADR-0031 §3).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0100](../complete/0100-spike-evaluate-the-backdrops-and-choose-the-fixes.md) and [ADR-0032](../../adrs/accepted/adr-0032-visible-backdrops.md).

## Completion Evidence (2026-12-28)

Shipped in #94 (`feat(web): make every backdrop visible`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for `backdropSky` across every phase, condition, season and theme, and for the page tokens. Playwright `backdrop-visible.spec.ts` decodes screenshots and measures the share of the screen that differs visibly (OKLab ΔE above 0.02) on a phone one screen down and on desktop, light by day and dark by night.
- **Measured.** Live sky 12 to 51 %, Seasons 47 to 68 %, Tideline 17 to 42 %, against a 10 % floor.
- **Deviation.** The dark lightness gap is 0.14, not 0.07, because the dark Live sky night measured 9.3 % on a phone; ADR-0032 records it. The fix also corrected the night-theme selectors, which had never matched (`data-theme="dark"` instead of `"night"`).
