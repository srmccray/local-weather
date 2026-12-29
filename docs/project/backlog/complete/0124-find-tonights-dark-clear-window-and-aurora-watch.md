---
id: 'TASK-0124'
title: "Find tonight's dark, clear window and the aurora watch"
status: Complete
prs: ["#107"]
created: 2026-12-28
target_bc: almanac
target_release: M19
slice_type: feat
persona: "Wren"
expected_lines: 240
dependencies:
  - TASK-0122
  - TASK-0123
governing_adrs:
  - ADR-0036
  - ADR-0014
  - ADR-0009
governing_prds:
  - PRD-0020
governing_stories:
  - US-0124
mutation_scope:
  - src/almanac/night_sky.py
---

# TASK-0124: Find tonight's dark, clear window and the aurora watch

## Summary
Tonight (ADR-0036 §2, §5, §6):

- **`almanac/night_sky.py` (pure).** From plain values (ADR-0014): tonight's astronomical night, the moon times and phase, `(hour, sky_cover_pct)` pairs, and `(start, kp)` periods.
  - `dark_hours`: whole hours inside the night with the moon down or under 25 % lit.
  - `stargazing`: the longest run of dark hours under 20 % cloud, at least 1 hour, with a moon note.
  - `aurora`: the highest Kp at or above 5.67 among periods that overlap the night, from the first such period, with `high` at 7.67 or more.
- **`almanac.json`.** `tonight` gains `{aurora, stargazing}`, each `null` when quiet. `ingestion` passes the forecast hours and the stored Kp periods.

**Docs:** the almanac reference ("Tonight").

## Problem Statement & Context
Nothing joins darkness, the moon, cloud and Kp (PRD-0020).

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd through the read-model publish:
  - 10 % cloud from 23:00 to 03:00 with a new moon gives that window, and 80 % gives none
  - a Kp of 6.33 after dusk gives the aurora watch, and Kp 4 does not
  - a June night with no astronomical darkness gives no window
- Hypothesis:
  - the window lies inside the night, every hour in it is dark and under 20 %, and no longer such run exists
  - aurora is `null` exactly when no overlapping period reaches 5.67

## Acceptance Criteria

```gherkin
Scenario: A clear new-moon night has a window
  Given 10 % cloud from 23:00 to 03:00 and a new moon
  When tonight is worked out
  Then the stargazing window is 23:00 to 03:00
  And with 80 % cloud there is none
```

## Mutation Testing Scope
- `src/almanac/night_sky.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- the window is maximal, inside the night, dark and clear; aurora null iff below threshold.

## Scope & Architectural Invariants
- Target Bounded Context: `almanac` (pure), wired by `ingestion`.
- Estimated Implementation Diff: about 240 lines.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002); `ingestion/read_models.py` is near 400, so the wiring goes in a helper.

## Research Notes
- [ADR-0036](../../adrs/accepted/adr-0036-aurora-watch-and-stargazing-window.md).

## Completion Evidence (2026-12-29)

- **Merged:** #107. `almanac.json` publishes `tonight`.
- **Tests:** a BDD of 4 scenarios, including the stored Kp reaching `almanac.json`. Hypothesis checks against brute-force references. Mutation testing on `night_sky` killed 254 of 269.
