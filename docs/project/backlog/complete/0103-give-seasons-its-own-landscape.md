---
id: 'TASK-0103'
title: "Give Seasons its own landscape"
status: Complete
prs: ["#94"]
created: 2026-12-28
target_bc: web
target_release: M15
slice_type: feat
persona: "Quinn"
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
  - US-0103
mutation_scope: []
---

# TASK-0103: Give Seasons its own landscape

## Summary
Seasons as a landscape (ADR-0032 §4):

- Two still SVG hill silhouettes, low and rolling like Whidbey's, along the bottom third, filled from `seasonColour` (the back hill at 0.55 opacity, the front at 0.8).
- They sit over the season-leaned sky gradient from TASK-0101.
- The colour is set by class and a custom property, never an inline `style` attribute in markup, so the CSP holds.

**Docs:** the web-frontend row and the how-to "Choose a backdrop".

## Problem Statement & Context
Seasons is a near-grey tint in December (winter chroma 0.03) and reads as nothing in particular (SPIKE-0100).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: the hill fill follows `seasonColour` for a date in each season.
- Playwright:
  - The hills render with the Seasons backdrop.
  - Their fill differs between a December and a June fixture date.
  - The visibility check passes.
  - There are no animations at all, under either motion setting.

## Acceptance Criteria

```gherkin
Scenario: Seasons shows a landscape in the season's colour
  Given the Seasons backdrop on June 21
  When the page loads
  Then hills in the summer gold sit along the bottom of the page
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

Shipped in #94 (`feat(web): give Seasons its own landscape`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for `hillColour` through the year. Playwright for the hills' colour changing with a fixed clock, and axe in both themes.
