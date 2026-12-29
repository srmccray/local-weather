---
id: 'TASK-0102'
title: "Let the backdrop show through the cards"
status: Complete
prs: ["#94"]
created: 2026-12-28
target_bc: web
target_release: M15
slice_type: feat
persona: "Quinn"
expected_lines: 160
dependencies:
  - TASK-0101
governing_adrs:
  - ADR-0032
  - ADR-0031
  - ADR-0003
governing_prds:
  - PRD-0022
governing_stories:
  - US-0102
mutation_scope: []
---

# TASK-0102: Let the backdrop show through the cards

## Summary
Translucent cards (ADR-0032 §3):

- With any backdrop but Minimal, cards other than the hero are `color-mix(in oklab, var(--surface-card) 84%, transparent)` with `backdrop-filter: blur(12px)`.
- Cards stay opaque without `@supports (backdrop-filter: blur(1px))`, under `prefers-reduced-transparency: reduce` and under `forced-colors: active`.
- The visibility check counts the inside of cards as well as the gaps.

**Docs:** the web-frontend row and the how-to "Choose a backdrop".

## Problem Statement & Context
Cards cover about three quarters of a phone screen, so an opaque card hides the backdrop where it matters most (SPIKE-0100).

## Definition of Done (Blackbox Frontdoor TDD)
- Playwright:
  - Each backdrop's card background is translucent, and Minimal's is opaque.
  - Under emulated `prefers-reduced-transparency: reduce` and forced colours, the cards are opaque.
  - axe passes with each backdrop in both themes.
  - The 5th-percentile body-text contrast inside a card stays at 7:1 or better.
- The `pwa` lab budget, with Tideline chosen, also passes.

## Acceptance Criteria

```gherkin
Scenario: The backdrop shows through a card
  Given the Tideline backdrop
  When I look at the 7-day outlook card
  Then its background is translucent and blurred
  And with reduced transparency it is opaque
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest across their whole input grid.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 160 lines.
- No new dependencies (ADR-0016). No new CSP origin, image or inline style attribute (TASK-0053).
- Motion is transform and opacity only (the motion lint), under ADR-0031 §7, and within TASK-0073's lab budget.
- No text sits on the backdrop without a plate or a card (ADR-0031 §3).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0100](../complete/0100-spike-evaluate-the-backdrops-and-choose-the-fixes.md) and [ADR-0032](../../adrs/accepted/adr-0032-visible-backdrops.md).

## Completion Evidence (2026-12-28)

Shipped in #94 (`feat(web): let the backdrop show through the cards`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Playwright for translucent cards with a 12 px blur on every backdrop but Minimal, and opaque cards under `prefers-reduced-transparency: reduce`, forced colours and Minimal. axe passes in both themes.
- **Deviation.** Dark cards are 76 % opaque rather than 84 %, to keep the backdrop visible behind them; contrast still passes.
