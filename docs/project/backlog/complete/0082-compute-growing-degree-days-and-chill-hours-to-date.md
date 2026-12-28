---
id: 'TASK-0082'
title: "Compute growing degree days and chill hours to date"
status: Complete
prs: ["#82"]
created: 2026-12-27
target_bc: almanac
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
  - US-0082
mutation_scope:
  - src/almanac/garden.py
---

# TASK-0082: Compute growing degree days and chill hours to date

## Summary
The season so far (ADR-0029 §2 and §3):

- **Pure `almanac/garden.py`.**
  - `gdd(tmax_c, tmin_c)` uses the modified method: base 50 °F, the maximum capped at 86 °F, and both values floored at 50 °F.
  - `season_gdd(days, normals, today)` returns degree days since January 1 and the normal to date.
  - `chill_hours(hours, today)` counts hours at or below 45 °F since the latest November 1, with an `estimated` count.
- **Inputs.**
  - The merged daily history `history.json` already uses.
  - The 1991–2020 normals.
  - ERA5 hourly `temperature_2m` at the town point, from the existing history adapter's `hourly`, stored in a new narrow table (migration).
  - For hours past ERA5's lag, the latest Open-Meteo vintage's short-lead hours.
- **`garden.json`.** A new read model, published daily by the collector. It is added to the read-model list and to the web's `readModels.ts` types.

**Docs:** `docs/reference/read-models.md` (`garden.json`) and `docs/explanation/garden-numbers.md` (the methods).

## Problem Statement & Context
There is no measure of the season so far (PRD-0012). Degree days and chill hours are the two numbers gardeners and extension services use, and both can be computed from data the collector already fetches (SPIKE-0080).

## Definition of Done (Blackbox Frontdoor TDD)
- `tests/features/garden.feature`:
  - a recorded year's degree days match a hand calculation within 1 degree day (PRD checkable outcome 2)
  - chill hours count the fixture's cold hours, and the ERA5-lag hours are flagged estimated
- Hypothesis:
  - `gdd` is 0 at or below 50 °F, never exceeds 36 °F-days a day, and is monotonic in each input
  - the season total is the sum of the days
  - chill hours never exceed the hours since November 1
- Mutation score of at least 80% on `almanac/garden.py`.

## Acceptance Criteria

```gherkin
Scenario: Degree days match a hand calculation
  Given a recorded year of daily history and the 1991-2020 normals
  When garden.json is published
  Then growing degree days to date match a hand calculation within 1 degree day
  And the normal to date uses the same modified base-50°F method
```

## Mutation Testing Scope
- `src/almanac/garden.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- gdd is bounded and monotonic; the season is the sum of its days; chill hours are bounded by elapsed hours.

## Scope & Architectural Invariants
- Target Bounded Context: `almanac`. `forecasts` does not import `almanac` (ADR-0014); composition wires them.
- Estimated Implementation Diff: about 340 lines.
- No new dependencies (ADR-0016). Provider requests stay at the town point (ADR-0021). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0080](../complete/0080-spike-choose-frost-rules-garden-sources-and-planner-rules.md) and ADR-0029.

## Completion Evidence (2026-12-28)

Shipped in #82 (`feat(almanac): publish growing degree days and chill hours to date`).

**Prod check (2026-12-28, town point only):**
- `garden.json` GDD 1774.5 against a 1583.8 normal over 361 days, 3 missing.
- After the 11:45 UTC history job filled ERA5 hourly, chill reads 536 hours through 15:00 UTC, 64 of them estimated (the recent days not yet in ERA5).

- **Mutation score:** `almanac/garden.py` 256/263.
- **Deviation.** The lag hours come from the C1035 station's hourly means, not from Open-Meteo vintages.
