---
id: 'TASK-0127'
title: "Put the wind beside the conditions on phones"
status: Complete
prs: ["#109"]
created: 2026-12-29
target_bc: web
target_release: M20
slice_type: feat
persona: "Wren"
expected_lines: 120
dependencies:
  - SPIKE-0126
governing_adrs:
  - ADR-0037
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0021
governing_stories:
  - US-0127
mutation_scope: []
---

# TASK-0127: Put the wind beside the conditions on phones

## Summary
- **Phones (ADR-0037 §2).** The wind compass moves into the hero condition column, under "Feels like", at 3.5rem, with its speed and gust text beside it.
- **Unchanged.** Desktop keeps its current layout, and the compass keeps its accessible name.

**Docs:** the dashboard how-to and the web-frontend reference.

## Problem Statement & Context
[SPIKE-0126](../complete/0126-spike-measure-the-phone-first-screen-and-pass-every-card.md) measured the phone layout at 360 × 800 and 412 × 915.

## Definition of Done (Blackbox Frontdoor TDD)
- **Playwright at 360 and 412 px, in both themes and both zones:**
  - the compass box is to the right of the temperature
  - it overlaps the condition column vertically
  - axe passes
- **Playwright at 1280 px:** the compass position matches today's (the regression guard).
- **Vitest:** the compass still renders its accessible label.

## Acceptance Criteria

```gherkin
Scenario: The compass shares a row with the conditions
  Given the dashboard on a 412 px phone
  When the hero loads
  Then the wind compass sits beside the condition text, not below the temperature
  And on a desktop the hero is unchanged
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; checked in Playwright and Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 120 lines.
- Phones only, below the 56rem container breakpoint; desktop unchanged (ADR-0037 §1).
- No new dependencies (ADR-0016). Every custom property is declared (the CSS invariant).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [ADR-0037](../../adrs/accepted/adr-0037-phone-first-screen.md).

## Completion Evidence (2026-12-29)

- **Merged:** #109.
- **Deployed:** 2026-12-29, Deploy workflow success by 07:46 UTC.
- **Layout:** the compass sits beside the conditions from a 20rem section. A 320 px phone keeps the stacked layout, and the reflow test passes.
