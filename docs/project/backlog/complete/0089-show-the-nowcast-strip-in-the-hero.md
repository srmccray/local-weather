---
id: 'TASK-0089'
title: "Show the nowcast strip in the hero"
status: Complete
prs: ["#84"]
created: 2026-12-27
target_bc: web
target_release: M12
slice_type: feat
persona: "Wren"
expected_lines: 280
dependencies:
  - TASK-0088
governing_adrs:
  - ADR-0030
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0013
governing_stories:
  - US-0089
mutation_scope: []
---

# TASK-0089: Show the nowcast strip in the hero

## Summary
The nowcast on the page (ADR-0030 §7):

- **The strip.** Below the hero sentence, 8 bars, one per 15 minutes, show the consensus rate, with a sentence:
  - "Light rain starting in about 15 min, easing by 3:40 PM"
  - "Moderate rain now, continuing past 5:15 PM"
  - "Showers possible in the next 2 hours"
  - "No rain in the next 2 hours", or, while a land-zone alert is active, "No rain shown in the next 2 hours; a Flood Watch is in effect"
- **Low confidence.** A low-confidence nowcast says so ("low confidence").
- **Accessibility.** The sentence sits in a polite live region that announces only a change of kind or start. The bars have a table. Bars do not animate under reduced motion.
- **Staleness.** The strip is hidden when `nowcast.json` is missing or more than 45 minutes old.
- **Budget.** It stays within TASK-0073's entry-bundle budget.

**Docs:** a web-frontend row, and the how-to section "Rain in the next two hours".

## Problem Statement & Context
The answer to "do I need a coat right now?" belongs at the top of the page (PRD-0013).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: the sentence table, including minutes rounded to 5, now, past the horizon, snow, low confidence and the alert caveat.
- Playwright:
  - the strip in both themes with axe
  - the stale state
  - the live region's text after a refresh
  - no animation under reduced motion

## Acceptance Criteria

```gherkin
Scenario: The hero shows the next two hours
  Given nowcast.json with light rain starting in 15 minutes
  When Wren opens the dashboard
  Then the hero strip says "Light rain starting in about 15 min"
  And the strip is hidden when nowcast.json is more than 45 minutes old
```

## Mutation Testing Scope
- None: no new domain module (UI only).

## Hypothesis Invariant Properties
- none; phrasing is table-tested.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 280 lines.
- No new dependencies (ADR-0016). Provider requests stay at the town point (ADR-0021). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0086](../complete/0086-spike-choose-the-rain-nowcast-method.md) and ADR-0030.

## Completion Evidence (2026-12-28)

Shipped in #84 (`feat(web): show the nowcast strip in the hero`).

- **Tests.** Vitest for the wording, minutes-until and stale rules. Playwright for the strip, its announcements and axe.
- **Fix during review.** The hero fetches `nowcast.json` alongside `now.json`, so a late strip cannot shift the layout.
