---
id: 'TASK-0096'
title: "Meet the 24 px target size"
status: Complete
prs: ["#90"]
created: 2026-12-28
target_bc: web
target_release: M14
slice_type: fix
persona: "Wren"
expected_lines: 120
dependencies: []
governing_adrs:
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0015
governing_stories:
  - US-0096
mutation_scope: []
---

# TASK-0096: Meet the 24 px target size

## Summary
**F2 (high, WCAG 2.2 SC 2.5.8).** The history heatmap's 365 day cells are 14 × 14 px and touch each other, and the Good day for… window buttons are 21 px tall. Give the window buttons a 24 px minimum height. Make the heatmap cells 24 px tall targets on coarse pointers (the grid already scrolls inside its own region), keeping the 14 px look on fine pointers only if the cell's hit area is still 24 px.

Touches: `web/src/history/`, `web/src/outlook/GoodDay.tsx`.

**Docs:** the web-frontend row for each touched card.

## Problem Statement & Context
Found by the UX review ([SPIKE-0094](../complete/0094-spike-review-the-dashboard-against-peer-apps.md), [the review](../../../explanation/ux-review-2027.md)).

## Definition of Done (Blackbox Frontdoor TDD)
Playwright: a target-size sweep at 412 and 1280 px finds no button or non-inline link under 24 × 24 px without 24 px spacing; the heatmap still opens a day with the keyboard and by tap.
- Both full e2e runs pass (local and `TZ=UTC`), the lab budget unchanged.

## Acceptance Criteria

```gherkin
Scenario: Every control is big enough to tap
  Given the dashboard on a phone
  When Wren looks for interactive controls
  Then every button and non-inline link is at least 24 by 24 CSS px, or has 24 px of clear space
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 120 lines.
- No new dependencies (ADR-0016). The Tideline identity stands (ADR-0027).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence (2026-12-28)

Shipped in #90 (`fix(web): meet the 24 px target size`). Deployed by the main-branch pipeline on 2026-12-28.

- **Measured.** A sweep at 412 and 1280 px finds no visible button, input, summary or non-inline link under 24 × 24 px.
- **Deviation.** The heatmap meets SC 2.5.8 through an equivalent "Open a day" picker, rather than 24 px cells on coarse pointers.
