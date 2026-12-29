---
id: 'TASK-0128'
title: "Tighten the phone hero so the 48-hour headline is on the first screen"
status: Complete
prs: ["#109"]
created: 2026-12-29
target_bc: web
target_release: M20
slice_type: feat
persona: "Wren"
expected_lines: 180
dependencies:
  - TASK-0127
governing_adrs:
  - ADR-0037
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0021
governing_stories:
  - US-0128
mutation_scope: []
---

# TASK-0128: Tighten the phone hero so the 48-hour headline is on the first screen

## Summary
- **Facts (ADR-0037 §3, §4).**
  - The hero facts use three columns on phones.
  - The normal chip is inline with the high and low.
  - The freshness age and its chip never split.
- **Guards (§5, §6).**
  - A Playwright inventory of every hero value.
  - Box checks: the 48-hour headline at 412 × 915 with one alert, and no lone hero value at 360 and 412.

**Docs:** the dashboard how-to.

## Problem Statement & Context
[SPIKE-0126](../complete/0126-spike-measure-the-phone-first-screen-and-pass-every-card.md) measured the phone layout at 360 × 800 and 412 × 915.

## Definition of Done (Blackbox Frontdoor TDD)
- **Playwright (`e2e/phone-first-screen.spec.ts`) in both zones:**
  - at 412 × 915 with the alert fixture, `.next48-caption` ends at or above 915
  - at 360 and 412 no `.hero-facts dd`, freshness age or chip is alone on its line
  - the inventory of hero labels and values matches the desktop one
  - axe passes in both themes
- **The lab perf test (TASK-0073):** CLS and LCP stay within budget.
- **Inventory test:** it fails if any fact is removed.

## Acceptance Criteria

```gherkin
Scenario: The 48-hour headline is on the first screen
  Given the dashboard on a 412 × 915 phone with one alert
  When it loads
  Then the 48-hour headline is fully inside the first screen
  And every hero value shown before is still shown
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; checked in Playwright and Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 180 lines.
- Phones only, below the 56rem container breakpoint; desktop unchanged (ADR-0037 §1).
- No new dependencies (ADR-0016). Every custom property is declared (the CSS invariant).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [ADR-0037](../../adrs/accepted/adr-0037-phone-first-screen.md).

## Completion Evidence (2026-12-29)

- **Merged:** #109.
- **Result:** at 412 × 915 with an alert, the 48-hour headline ends at 834 px (it started at 940), and the hero is 541 px instead of 671.
- **Tests:** the inventory matches desktop, and the split guard passes with wider text.
