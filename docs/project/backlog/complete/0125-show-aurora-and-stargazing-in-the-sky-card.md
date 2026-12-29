---
id: 'TASK-0125'
title: "Show aurora and stargazing in the Sky card"
status: Complete
prs: ["#107"]
created: 2026-12-28
target_bc: web
target_release: M19
slice_type: feat
persona: "Wren"
expected_lines: 160
dependencies:
  - TASK-0124
governing_adrs:
  - ADR-0036
  - ADR-0003
governing_prds:
  - PRD-0020
governing_stories:
  - US-0125
mutation_scope: []
---

# TASK-0125: Show aurora and stargazing in the Sky card

## Summary
At most two lines at the top of the Sky card, from `almanac.json` `tonight`:

- **Aurora.** "Aurora possible tonight: Kp 6 forecast after 10 PM. Look north." When `high` is set, it adds "It may be high in the sky."
- **Stargazing.** "Clear and dark 11 PM–3 AM; moon sets 12:40 AM."
- **Quiet.** Nothing when both are `null`. The times are in the home zone.

**Docs:** the dashboard how-to (Sun and moon) and the web-frontend reference.

## Problem Statement & Context
PRD-0020 outcomes 1 and 2 are seen in the Sky card.

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: the text for each state, with the times formatted in the home zone.
- Playwright:
  - with fixtures of Kp 6.33 and a clear window, both lines show, with axe in light and dark
  - with Kp 4 and 80 % cloud, neither shows
  - both checks run in the local zone and in UTC

## Acceptance Criteria

```gherkin
Scenario: The Sky card says aurora is possible
  Given a Kp forecast of 6.33 after dusk and clear skies
  When I open the dashboard
  Then the Sky card says "Aurora possible tonight"
  And with Kp 4 it says nothing about aurora
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; checked in Vitest and Playwright.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 160 lines.
- No new dependencies (ADR-0016) and no new CSP origin.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [ADR-0036](../../adrs/accepted/adr-0036-aurora-watch-and-stargazing-window.md).

## Completion Evidence (2026-12-29)

- **Merged:** #107.
- **Web:** the Sky card shows the aurora and stargazing lines when they apply and nothing on a quiet night.
- **Tests:** Playwright 300 in each zone, with axe in the Day and Night themes.
