---
id: 'TASK-0085'
title: "Show the “good day for” planner in the outlook"
status: Complete
prs: ["#82"]
created: 2026-12-27
target_bc: web
target_release: M11
slice_type: feat
persona: "Wren"
expected_lines: 260
dependencies:
  - TASK-0084
governing_adrs:
  - ADR-0029
  - ADR-0014
  - ADR-0021
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0012
governing_stories:
  - US-0085
mutation_scope: []
---

# TASK-0085: Show the “good day for” planner in the outlook

## Summary
The planner on the page:

- **Outlook.** A "Good day for…" section lists, per activity, the next window in the owner's zone (for example "Painting: tomorrow 11 AM–4 PM"), or says plainly that none fits in the forecast horizon, with the first failing reason.
- **Day sheet.** Tapping a window opens TASK-0070's sheet on that day.
- **Bundle.** It stays within TASK-0073's entry-bundle budget.

**Docs:** a web-frontend row and the how-to "Plan an outdoor job".

## Problem Statement & Context
The planner's windows are only useful where the week is already read: the outlook (PRD-0012).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: window phrasing across midnight, today and tomorrow, the no-window text, and the zone.
- Playwright: the section with a fixture `planner.json`, opening the day sheet from a window, and axe in both themes.

## Acceptance Criteria

```gherkin
Scenario: The outlook lists the next window per activity
  Given planner.json with a painting window tomorrow and no kayaking window this week
  When Wren opens the outlook
  Then it says when the painting window starts and ends in the owner's zone
  And it says plainly that no kayaking window fits this week
```

## Mutation Testing Scope
- None: no new domain module (UI and provider wiring only).

## Hypothesis Invariant Properties
- none; phrasing is table-tested.

## Scope & Architectural Invariants
- Target Bounded Context: `web`. `forecasts` does not import `almanac` (ADR-0014); composition wires them.
- Estimated Implementation Diff: about 260 lines.
- No new dependencies (ADR-0016). Provider requests stay at the town point (ADR-0021). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0080](../complete/0080-spike-choose-frost-rules-garden-sources-and-planner-rules.md) and ADR-0029.

## Completion Evidence (2026-12-28)

Shipped in #82 (`feat(web): show the good-day planner in the outlook`).

- **Tests.** Vitest for the wording, and Playwright for the windows, the blocker and focus returning to the window button.
- **Docs.** The how-to "Plan an outdoor job".
