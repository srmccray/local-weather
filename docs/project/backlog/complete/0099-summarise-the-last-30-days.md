---
id: 'TASK-0099'
title: "Summarise the last 30 days"
status: Complete
prs: ["#90"]
created: 2026-12-28
target_bc: web
target_release: M14
slice_type: fix
persona: "Quinn"
expected_lines: 110
dependencies: []
governing_adrs:
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0015
governing_stories:
  - US-0099
mutation_scope: []
---

# TASK-0099: Summarise the last 30 days

## Summary
**Task benchmark: "What were the last 30 days like?"** On a phone it is about 6 screens down, and the answer is 30 cells of a 365-cell heatmap with no summary. Add a pure `last30` summary from `history.json` (the mean of daily means against the mean normal, the rain total against the summed normal, and the count of missing days) as the history card's first line.

Touches: `web/src/history/`.

**Docs:** the web-frontend row for each touched card.

## Problem Statement & Context
Found by the UX review ([SPIKE-0094](../complete/0094-spike-review-the-dashboard-against-peer-apps.md), [the review](../../../explanation/ux-review-2027.md)).

## Definition of Done (Blackbox Frontdoor TDD)
Vitest: `last30` over complete, partly missing and all-missing windows, rounding, and the wording. Playwright: the line under The last year with the fixture, axe in both themes.
- Both full e2e runs pass (local and `TZ=UTC`), the lab budget unchanged.

## Acceptance Criteria

```gherkin
Scenario: The last 30 days in one line
  Given 30 days of history with normals
  When Quinn opens Climate
  Then the history card leads with the 30-day mean temperature against normal and the rain total against normal
  And missing days are counted, not hidden
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 110 lines.
- No new dependencies (ADR-0016). The Tideline identity stands (ADR-0027).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence (2026-12-28)

Shipped in #90 (`feat(web): summarise the last 30 days`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for the window, missing days, incomplete normals and both units. Playwright for the line with the fixture's 5 hollow days.
