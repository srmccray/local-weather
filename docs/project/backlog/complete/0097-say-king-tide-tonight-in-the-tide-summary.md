---
id: 'TASK-0097'
title: "Say king tide tonight in the tide summary"
status: Complete
prs: ["#90"]
created: 2026-12-28
target_bc: web
target_release: M14
slice_type: fix
persona: "Wren"
expected_lines: 90
dependencies: []
governing_adrs:
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0015
governing_stories:
  - US-0097
mutation_scope: []
---

# TASK-0097: Say king tide tonight in the tide summary

## Summary
**Task benchmark: "Is tonight a king tide?"** The answer is only in a 5 px chart label or the third item of the list below the chart. Add the next king high within 24 h to the summary line under the Tides heading, saying "tonight" when the high falls between 18:00 and 06:00 local, and otherwise "today" or "tomorrow" by its local date.

Touches: `web/src/coast/TideCard.tsx`, `web/src/coast/tideCurve.ts`.

**Docs:** the web-frontend row for each touched card.

## Problem Statement & Context
Found by the UX review ([SPIKE-0094](../complete/0094-spike-review-the-dashboard-against-peer-apps.md), [the review](../../../explanation/ux-review-2027.md)).

## Definition of Done (Blackbox Frontdoor TDD)
Vitest: the summary wording at a king high tonight, today, beyond 24 h and none. Playwright: the sentence appears with a king fixture and is absent without one; axe.
- Both full e2e runs pass (local and `TZ=UTC`), the lab budget unchanged.

## Acceptance Criteria

```gherkin
Scenario: A king tide is said in words
  Given a king high within the next 24 hours
  When Wren opens Coast
  Then the tide summary reads "King tide tonight at 12:51 AM, 10.2 ft" (or "today" and that time)
  And with no king high in the next 24 hours the summary does not mention one
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 90 lines.
- No new dependencies (ADR-0016). The Tideline identity stands (ADR-0027).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence (2026-12-28)

Shipped in #90 (`feat(web): say king tide tonight in the tide summary`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for the 24 h window and the tonight, today and tomorrow boundaries. Playwright for the sentence appearing with a king fixture and absent without one.
