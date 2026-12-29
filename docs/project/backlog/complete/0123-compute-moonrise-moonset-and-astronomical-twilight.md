---
id: 'TASK-0123'
title: "Compute moonrise, moonset and astronomical twilight"
status: Complete
prs: ["#107"]
created: 2026-12-28
target_bc: almanac
target_release: M19
slice_type: feat
persona: "Wren"
expected_lines: 220
dependencies:
  - SPIKE-0121
governing_adrs:
  - ADR-0036
  - ADR-0009
governing_prds:
  - PRD-0020
governing_stories:
  - US-0123
mutation_scope:
  - src/almanac/moon_times.py
  - src/almanac/sun.py
---

# TASK-0123: Compute moonrise, moonset and astronomical twilight

## Summary
The sky times (ADR-0036 §3, §4):

- **`almanac/moon_times.py` (pure).**
  - `moon_position(at)` uses the main terms of Meeus chapter 47.
  - `moon_altitude(at, lat, lon)` converts it to the local altitude.
  - `moon_events(day, lat, lon, zone)` searches the local day for moonrise and moonset at +0.125°, either of which may be `None`.
- **`almanac/sun.py`.** `astronomical_dawn` and `astronomical_dusk` (zenith 108°); `None` when the sun never reaches −18°.
- **`almanac.json`.** Each day gains `moonrise`, `moonset`, `astronomical_dawn` and `astronomical_dusk`.
- **The Sky card.** It shows moonrise and moonset beside the phase.

**Docs:** the almanac reference.

## Problem Statement & Context
The almanac has no moon times and no astronomical twilight, so there is no way to say when the sky is truly dark (SPIKE-0121).

## Definition of Done (Blackbox Frontdoor TDD)
- Table tests against the seven USNO vectors recorded in SPIKE-0121 (`tests/fixtures/usno_sky.json`): moon events within 5 minutes, astronomical twilight within 2 minutes, and a missing event where USNO has none.
- Hypothesis:
  - the moon's altitude is within ±90°
  - a rise is followed by a set within 25 hours
  - astronomical dusk is after civil dusk
- Vitest and Playwright: the Sky card shows the moon times.

## Acceptance Criteria

```gherkin
Scenario: Moonrise and moonset match USNO
  Given the USNO times for Greenbank on 2027-01-15
  When the almanac computes the moon times
  Then moonset and moonrise are within 5 minutes of USNO
```

## Mutation Testing Scope
- `src/almanac/moon_times.py` and `src/almanac/sun.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- altitude bounds; rise and set alternate; astronomical dusk is after civil dusk, and astronomical dawn before civil dawn.

## Scope & Architectural Invariants
- Target Bounded Context: `almanac`.
- Estimated Implementation Diff: about 220 lines.
- No new dependencies (ADR-0016); no network.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0121](../complete/0121-spike-swpc-kp-the-aurora-threshold-and-the-darkness-rules.md) §Findings, "The moon".

## Completion Evidence (2026-12-29)

- **Merged:** #107.
- **Accuracy:** on the seven USNO days every moonrise and moonset is within 0.6 min, and the two days with no rise give none.
- **Mutation testing:** moon_times 88 %, sun 87 %.
