---
id: 'TASK-0087'
title: "Compute the two-hour rain nowcast"
status: Complete
prs: ["#84", "#86"]
created: 2026-12-27
target_bc: forecasts
target_release: M12
slice_type: feat
persona: "Wren"
expected_lines: 320
dependencies: []
governing_adrs:
  - ADR-0030
  - ADR-0020
  - ADR-0021
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0013
governing_stories:
  - US-0087
mutation_scope:
  - src/forecasts/nowcast.py
---

# TASK-0087: Compute the two-hour rain nowcast

## Summary
The nowcast from Open-Meteo's 15-minute forecast (ADR-0030 §1 to §5):

- **Pure `forecasts/nowcast.py`.**
  - `slots(payload, models, now)` reads `minutely_15` `precipitation` and `snowfall` per model for the 8 slots from now's 15-minute slot.
  - `nowcast(slots, alerts)` returns a `Nowcast`: kind (`dry`, `showers` or `rain`), start, end, intensity (`light`, `moderate`, `heavy`), snow or rain, confidence, and the land-zone alert it defers to.
  - `nowcast_doc` builds the `nowcast.json` body: the kind and timings, plus each slot's consensus rate for the strip.
- **Provider.** `providers/open_meteo.py` gains `nowcast_params()` at the town point, with both models and `forecast_minutely_15=8`.
- **Fixtures.** One recorded response (dry), plus fixtures in the recorded shape for rain at a known start, rain already falling, scattered cells, disagreeing models, a model missing, and snow.

**Docs:** `docs/explanation/rain-nowcast.md`, covering the rules and why radar extrapolation was rejected.

## Problem Statement & Context
The finest forecast held is hourly, so "Rain likely after 2 AM" cannot say "starting in 15 minutes" (PRD-0013). The 3 km CONUS models already publish 15-minute precipitation through the Open-Meteo port (SPIKE-0086).

## Definition of Done (Blackbox Frontdoor TDD)
- `tests/features/nowcast.feature`, covering PRD checkable outcomes 1 and 2:
  - the start within 10 minutes on the known-start fixture
  - "dry" on the dry fixture
  - "showers" without a start on the scattered fixture
- Hypothesis:
  - the start comes before the end
  - a dry input yields no start
  - more rain in every slot never turns rain into dry
  - confidence is never high with one model
- Mutation score of at least 80% on `forecasts/nowcast.py`.

## Acceptance Criteria

```gherkin
Scenario: Rain starting soon at the town point
  Given a recorded-shape 15-minute forecast where rain reaches the town point at 15:15
  When the nowcast is computed at 15:00
  Then it says light rain starts at 15:15, within 10 minutes
  And on a dry forecast it says there is no rain in the next 2 hours
  And with scattered cells it says showers are possible without a start time
```

## Mutation Testing Scope
- `src/forecasts/nowcast.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- start before end; dry has no start; more rain never yields dry; one model is never high confidence.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts`.
- Estimated Implementation Diff: about 320 lines.
- No new dependencies (ADR-0016). Provider requests stay at the town point (ADR-0021). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0086](../complete/0086-spike-choose-the-rain-nowcast-method.md) and ADR-0030.

## Completion Evidence (2026-12-28)

Shipped in #84 (`feat(forecasts): compute the two-hour rain nowcast`), with the slot fix in #86.

- **Prod check (2026-12-28 17:09 UTC).** `nowcast.json` was `dry` at `high` confidence from `ncep_rrfs_conus` and `gfs_hrrr`.
- It had 7 slots, not 8, because Open-Meteo's first `minutely_15` label covers the quarter-hour already past. #86 asks for 9 labels.
- **Mutation score:** `forecasts/nowcast.py` 232/256.
