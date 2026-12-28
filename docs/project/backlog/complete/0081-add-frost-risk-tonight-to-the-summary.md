---
id: 'TASK-0081'
title: "Add frost risk tonight to the summary"
status: Complete
prs: ["#82"]
created: 2026-12-27
target_bc: forecasts
target_release: M11
slice_type: feat
persona: "Wren"
expected_lines: 320
dependencies: []
governing_adrs:
  - ADR-0029
  - ADR-0014
  - ADR-0021
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0012
governing_stories:
  - US-0081
mutation_scope:
  - src/forecasts/frost.py
---

# TASK-0081: Add frost risk tonight to the summary

## Summary
Tonight's frost level from the hourly forecast at the town point (ADR-0029 §1):

- **Pure `forecasts/frost.py`.**
  - `frost(hours, night)` returns the level (`none`, `light`, `hard` or `killing`), the start hour, the night's low, and whether the night is clear and calm.
  - The night is local 18:00 to 10:00.
  - Dew point at or below 0 °C words it as a white frost.
- **`now.json`.** A `frost` block, published with the summary.
- **Summary.** `forecasts/summary.py` gains a `frost` clause ahead of the existing freeze clause, for example "Frost likely after 2 AM (low 31°F, clear and calm)". The web phrases the time and units as it already does for clauses.

**Docs:**
- `docs/reference/read-models.md`: the `frost` block
- the how-to "What the summary says"

## Problem Statement & Context
Wren reads the low and guesses how clear and calm the night will be (PRD-0012). The NWS bands for the Pacific Northwest (SPIKE-0080) separate a clear, calm 33–36 °F night, which frosts, from a cloudy one, which does not.

## Definition of Done (Blackbox Frontdoor TDD)
- `tests/features/frost.feature`: the PRD's two fixture nights through the read-model publish frontdoor.
- Hypothesis:
  - a colder night never has a lower level
  - clouding or windier hours never raise the level
  - the start is the first qualifying hour
- Mutation score of at least 80% on `forecasts/frost.py`.
- Vitest: the clause text in °F and °C. Playwright: the hero summary with a frost fixture, and axe.

## Acceptance Criteria

```gherkin
Scenario: Frost on a clear, calm night
  Given a forecast night with a 30°F low, 10% sky cover and 1 m/s wind
  When the read models are published
  Then the summary says "Frost likely after" the first frost hour, with a light level
  And on a cloudy night with a 33°F low there is no frost clause
```

## Mutation Testing Scope
- `src/forecasts/frost.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- a colder night never lowers the level; more cloud or wind never raises it.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts`. `forecasts` does not import `almanac` (ADR-0014); composition wires them.
- Estimated Implementation Diff: about 320 lines.
- No new dependencies (ADR-0016). Provider requests stay at the town point (ADR-0021). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0080](../complete/0080-spike-choose-frost-rules-garden-sources-and-planner-rules.md) and ADR-0029.

## Completion Evidence (2026-12-28)

Shipped in #82 (`feat(forecasts): warn of frost tonight in the summary`).

- **Prod check (2026-12-28).** `now.json` carries the frost block (level `none` on a mild night).
