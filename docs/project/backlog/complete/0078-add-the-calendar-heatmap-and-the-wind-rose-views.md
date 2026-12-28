---
id: 'TASK-0078'
title: "Add the calendar heatmap and the wind rose views"
status: Complete
prs: ["#78"]
created: 2026-12-27
target_bc: web
target_release: M10
slice_type: feat
persona: "Wren"
expected_lines: 340
dependencies:
  - TASK-0077
governing_adrs:
  - ADR-0028
  - ADR-0016
governing_prds:
  - PRD-0016
governing_stories:
  - US-0078
mutation_scope:
  - src/analytics/wind_rose.py
---

# TASK-0078: Add the calendar heatmap and the wind rose views

## Summary
The two longer-range views:

- **Calendar.** `explore/CalendarView.tsx` shows any year of `daily_history` (`daily.tmax_c`, `daily.precip_mm`, …), from 1895 on. It reuses `history/calendar.ts` for the layout and bins. A year stepper and the table equivalent come from the same rows.
- **Wind rose API.** `GET /api/v1/wind-rose?station=&from=&to=` is computed in pure `analytics/wind_rose.py`:
  - 16 sectors of 22.5° centred on north
  - 4 speed bins (calm < 0.5 m/s is counted apart; then < 4, 4–8, 8–13 and ≥ 13 m/s)
  - hours, not rows, so a 6-minute station isn't weighted 10× (the hourly mean vector per hour)
- **Wind rose view.** `explore/WindRoseView.tsx` draws stacked wedges with a radial scale, speed bins in units (mph or m/s), and a table of sector × bin.

**Docs:** `data-explorer.md`.

## Problem Statement & Context
Seasons, dry spells and the prevailing wind aren't visible in a line chart over a short range (PRD-0016, "What good looks like" item 2).

## Definition of Done (Blackbox Frontdoor TDD)
- `tests/features/explorer_api.feature` gains the wind-rose scenario.
- Hypothesis: the sector sums plus calms equal the hour count, a direction of 348.75° lands in N and 11.24° in N, and rotating every direction by 22.5° shifts every sector by one.
- Playwright: both views with tables, and axe in both themes.
- Mutation score of at least 80% on `analytics/wind_rose.py`.

## Acceptance Criteria

```gherkin
Scenario: The wind rose counts calms apart
  Given observations with 10 calm hours and 30 hours from the south-southwest
  When Wren opens the wind rose for that range
  Then the SSW sector holds 30 hours and the rose reports 10 calm hours separately
  And the table equivalent has the same counts
```

```gherkin
Scenario: Any year of history as a calendar
  Given daily history for 1950
  When Wren opens the calendar for 1950 and daily high temperature
  Then 365 days are drawn and the table lists the same values
```

## Mutation Testing Scope
- `src/analytics/wind_rose.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- Sector assignment is total and rotation-equivariant. Counts are conserved across bins.

## Scope & Architectural Invariants
- Target Bounded Context: `web`. Pure logic lives in `analytics` or `web/src/explore`; routes live in `composition` (ADR-0007).
- Estimated Implementation Diff: about 340 lines.
- No new dependencies. Charts are hand-made SVG (ADR-0016).
- No precise home position in any response, log or fixture (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- SPIKE-0074. The calendar reuses TASK-0025's bins.

## Completion Evidence (2026-12-28)

Shipped in #78 (`feat(web): add the calendar heatmap and wind rose explorer views`).

- **Prod check (2026-12-28).** `/wind-rose` for KPAE over 7 days returned 64 hours.
- **Mutation score:** `analytics/wind_rose.py` 87/94.
- **Tests.** Playwright for the 1950 calendar (365 days, one missing) and the 10-calm/30-SSW rose.
