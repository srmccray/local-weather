---
id: 'TASK-0129'
title: "Fix the phone pass findings"
status: Complete
prs: ["#109"]
created: 2026-12-29
target_bc: web
target_release: M20
slice_type: feat
persona: "Wren"
expected_lines: 100
dependencies:
  - SPIKE-0126
governing_adrs:
  - ADR-0037
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0021
governing_stories:
  - US-0129
mutation_scope: []
---

# TASK-0129: Fix the phone pass findings

## Summary
The three card defects from SPIKE-0126 (ADR-0037 §7):
- **Tides.** The "King tide" badge is inline with its high in the tide list.
- **The last year.** The day picker keeps the date field and "Open" on one row.
- **Next 48 hours.** The chance axis labels ("100%", "0%") sit inside the plot padding, clear of the plot and the line.

**Docs:** none beyond the commit (layout only).

## Problem Statement & Context
[SPIKE-0126](../complete/0126-spike-measure-the-phone-first-screen-and-pass-every-card.md) measured the phone layout at 360 × 800 and 412 × 915.

## Definition of Done (Blackbox Frontdoor TDD)
- **Playwright at 360 px:**
  - "King tide" shares a line box with its high
  - "Open" shares a row with the date field
  - the chance labels do not intersect the plot area or the chance line
  - axe passes
- **The same checks at 412 and 1280**, so no width regresses.

## Acceptance Criteria

```gherkin
Scenario: No badge or button is orphaned at 360 px
  Given the dashboard on a 360 px phone
  When I read the tide list and the day picker
  Then "King tide" is on the same line as its high
  And "Open" is on the same row as the date field
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; checked in Playwright and Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 100 lines.
- Phones only, below the 56rem container breakpoint; desktop unchanged (ADR-0037 §1).
- No new dependencies (ADR-0016). Every custom property is declared (the CSS invariant).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [ADR-0037](../../adrs/accepted/adr-0037-phone-first-screen.md).

## Completion Evidence (2026-12-29)

- **Merged:** #109.
- **Fixes:** the King tide badge, the day picker row and the axis label room (`plotEdges`, 32/40 px).
- **Tests:** Playwright 328 in each zone. A follow-up commit held the layout with CI's wider fonts.
