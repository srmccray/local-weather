---
id: 'TASK-0084'
title: "Find “good day for” windows for mowing, painting and kayaking"
status: Complete
prs: ["#82"]
created: 2026-12-27
target_bc: forecasts
target_release: M11
slice_type: feat
persona: "Wren"
expected_lines: 340
dependencies:
  - TASK-0081
governing_adrs:
  - ADR-0029
  - ADR-0014
  - ADR-0021
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0012
governing_stories:
  - US-0084
mutation_scope:
  - src/forecasts/planner.py
---

# TASK-0084: Find “good day for” windows for mowing, painting and kayaking

## Summary
Window finding (ADR-0029 §5):

- **Pure `forecasts/planner.py`.**
  - `RULES` is a data table per activity: per-hour predicates, context rules and a minimum length.
  - `windows(hours, context, rules)` returns maximal runs of hours that satisfy every rule. The context holds:
    - past rain hours
    - tides as plain low/high marks
    - daylight spans
    - small craft advisory spans for PZZ133 and PZZ134
  - Each window carries its start, end and the reason the next hour fails.
- **Composition.** It builds the context from the observation rollups, `tides`, `almanac/sun.py` (town point) and marine alerts, so `forecasts` imports no `almanac` (ADR-0014).
- **`planner.json`.** A new read model, published hourly with `hourly.json`. It holds the next 3 windows per activity over the forecast horizon.

**Docs:** `docs/reference/read-models.md` (`planner.json`) and the rules table in `docs/explanation/garden-numbers.md`.

## Problem Statement & Context
Finding a dry, calm window means scanning the 48-hour chart by eye (PRD-0012). The rules are simple bounds, so they are data, and a property test can check them.

## Definition of Done (Blackbox Frontdoor TDD)
- `tests/features/planner.feature`: mowing waits out 24 h after rain, painting refuses a humid afternoon, and kayaking needs a rising tide in daylight with no small craft advisory.
- Hypothesis (PRD checkable outcome 3):
  - every hour inside every window satisfies every rule of its activity
  - windows are maximal and do not overlap
  - none is shorter than its minimum
- Mutation score of at least 80% on `forecasts/planner.py`.

## Acceptance Criteria

```gherkin
Scenario: Every window keeps every rule
  Given hourly forecasts, tides, daylight and marine advisories
  When the planner finds windows for each activity
  Then every hour inside every window satisfies every rule of its activity
  And no window is shorter than its activity's minimum
```

## Mutation Testing Scope
- `src/forecasts/planner.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- every window satisfies every rule for every hour; windows are maximal, disjoint and at least the minimum length.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts`. `forecasts` does not import `almanac` (ADR-0014); composition wires them.
- Estimated Implementation Diff: about 340 lines.
- No new dependencies (ADR-0016). Provider requests stay at the town point (ADR-0021). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0080](../complete/0080-spike-choose-frost-rules-garden-sources-and-planner-rules.md) and ADR-0029.

## Completion Evidence (2026-12-28)

Shipped in #82 (`feat(forecasts): find good-day windows for mowing, painting and kayaking`).

- **Prod check (2026-12-28).** `planner.json` held 3 mow windows, 0 paint (blocked by rain) and 3 kayak, to a 2027-01-05 horizon.
- **Mutation score:** `forecasts/planner.py` 189/199.
- **Fix during review.** A rising tide now needs the next known turn to be a high.
