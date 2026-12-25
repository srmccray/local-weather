---
id: 'TASK-0021'
title: "Render the tide curve with king-tide and coastal-flood flags"
status: Complete
prs: ["#48"]
created: 2026-12-24
target_bc: web
target_release: M5
slice_type: feat
persona: "Wren"
expected_lines: 390
dependencies:
  - TASK-0014
  - TASK-0013
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0006
governing_stories:
  - US-0021
mutation_scope:
  - src/almanac/tides.py
---

# TASK-0021: Render the tide curve with king-tide and coastal-flood flags

## Summary
A 48-hour tide curve for Greenbank on the dashboard, with high/low labels, a now marker, the observed surge, and two flags: `King tide` and an active Coastal Flood alert.

**Backend (`almanac`, pure; collection in `ingestion`):**
- **A year ahead of highs.** The daily `coops-tides` run asks for 366 days of Greenbank (9447883) `hilo` predictions instead of 30, in one request (CO-OPS allows a year of high/low predictions per request). That is about 1,400 extremes, upserted in place as today. A new recorded fixture covers the year.
- **King tide threshold.** `almanac.tides.king_threshold(highs)` is the 98th percentile (nearest rank) of the predicted highs in the next 365 days, or `None` with fewer than 50 highs. "The year" is the coming 365 days, so the flag never depends on which calendar month it is.
- **`tides.json`** gains `king_threshold_m`, and each extreme gains `king` (a high at or above the threshold). It still lists 7 days of extremes, so the document size barely changes.

**Web (`web/src/coast/`):**
- `tideCurve.ts` (pure):
  - **Curve:** the height at any time is the cosine interpolation between the bracketing extremes. This is the standard harmonic approximation between a high and a low, within a few centimetres of the 6-minute predictions here.
  - **Direction:** `rising` or `falling` by the next extreme's kind.
  - **Path:** the 48-hour path, sampled every 10 minutes.
- `TideCard.tsx`:
  - **Curve:** an SVG curve for the next 48 hours, starting 6 h back, with the time of each high and low and its height. Heights are in ft or m by the unit toggle.
  - **Now marker:** shows the interpolated height and `rising`/`falling`.
  - **Flags:**
    - `King tide` on a high flagged `king`.
    - A `Coastal Flood` badge when `alerts.json` has an active alert whose event starts with "Coastal Flood". Selecting it opens the TASK-0019 alert dialog.
  - **Surge:** the latest Port Townsend surge ("Running 0.27 m above predicted at Port Townsend, 10 min ago"). When its size is at least 0.1 m, a dashed "with surge" curve is drawn: the prediction plus the latest surge, labelled as an estimate.
  - **Night shading:** reuses `nightIntervals` (TASK-0018).

**Docs:**
- `collector.md`: the 366-day fetch, `king_threshold_m` and `king`.
- How-to "Use the dashboard": the tide card.

## Problem Statement & Context
King tides plus low pressure and onshore wind cause shoreline flooding on Whidbey in winter.

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0021`](../../user_stories/accepted/us-0021-render-the-tide-curve-with-king-tide-and-coastal-f.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: King tide is flagged
  Given the recorded year of Greenbank high/low predictions
  When the tides run and the read models are published
  Then `tides.json` has the 98th-percentile `king_threshold_m`, and a high at or above it is marked `king`
  And the tide card labels that high `King tide`
```

```gherkin
Scenario: Now marker sits on the curve
  Given the current time between a low and a high in `tides.json`
  When the tide card renders
  Then the marker shows the interpolated height between them and `rising`
```

```gherkin
Scenario: An active Coastal Flood alert flags the card
  Given `alerts.json` with an active Coastal Flood Advisory
  When the tide card renders
  Then it shows a `Coastal Flood` badge that opens the alert text
```

```gherkin
Scenario: Observed surge is shown with the prediction
  Given a latest Port Townsend surge of +0.27 m
  When the tide card renders
  Then it says the water is running 0.27 m above predicted and draws the dashed "with surge" curve
```

## Mutation Testing Scope
- `src/almanac/tides.py` (with `king_threshold`) at >=80% under Mutmut (ADR-0009).
- `web/src/coast/tideCurve.ts` is covered by Vitest boundary tables and seeded generative checks (Mutmut covers Python only).

## Hypothesis Invariant Properties
- `king_threshold`: at most 2% of the highs lie strictly above it, it equals one of the highs, and it never decreases when a higher high is added.
- (Vitest, seeded) the interpolated height stays between the bracketing extremes, equals them at their times, and moves monotonically between them.

## Scope & Architectural Invariants
- Target bounded context: `almanac` (the threshold), `ingestion` (the longer fetch) and `web` (the card).
- estimated_lines: 390.
- Touched source files stay strictly under 500 lines (ADR-0002).
- No new dependency. The curve reuses the TASK-0018 scale, path and night primitives.


- **CO-OPS limits:** a high/low prediction request may span a year; 6-minute data is limited to a month. `coops-tides` stays one request per day.
- **Why the coming 365 days:** a calendar-year threshold would change every January 1. The rolling year uses the predictions already fetched.
- **Surge station:** Greenbank (9447883) is a subordinate prediction station with no water-level sensor. The surge is Port Townsend's (9444900), labelled as such (TASK-0014).

## Completion Evidence (2026-12-25)

`coops-tides` now asks CO-OPS for 366 days of Greenbank predictions in one request. The recorded year from 2026-12-25 has 1,414 extremes, a king threshold of 3.964 m and king highs on Dec 26, 27 and 28. Prod `tides.json` (22:10 UTC) carries `king_threshold_m` and flags the 2026-12-26 15:25Z high (4.154 m) as `king`. Until the next daily fetch (about 2026-12-26 20:34Z), prod still holds the 30-day fetch (115 extremes), so its threshold is 4.123 m, computed from that window. The year-long fetch replaces it on that run. The card cosine-interpolates the curve, marks now with rising or falling, shades night, links the Coastal Flood badge to the alert (now a shared `AlertDialog`), and dashes a with-surge estimate when |surge| >= 0.1 m. Mutation: `almanac.tides` 98%. Deployed from #48 on 2026-12-25 (the deploy job succeeded at f2f4a2a; the bundle in the site bucket contains the tide, marine and radar cards). CI passed pytest, Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
