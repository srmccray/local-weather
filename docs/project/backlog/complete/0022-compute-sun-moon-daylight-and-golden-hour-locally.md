---
id: 'TASK-0022'
title: "Compute sun, moon, daylight and golden hour locally"
status: Complete
prs: ["#45"]
created: 2026-12-24
target_bc: almanac
target_release: M5
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - TASK-0008
governing_adrs:
  - ADR-0022
  - ADR-0014
governing_prds:
  - PRD-0006
governing_stories:
  - US-0022
mutation_scope:
  - src/almanac/sun.py
  - src/almanac/moon.py
---

# TASK-0022: Compute sun, moon, daylight and golden hour locally

## Summary
Pure `almanac` astronomy for the town point (48.09, -122.58), with no provider and no new dependency. The town point rather than the home: the difference is under 10 seconds of sunrise, and nothing derived from the precise home leaves SSM (ADR-0021).

**Sun** (`src/almanac/sun.py`, the NOAA solar-position equations):
- `solar_events(date, lat, lon)`: sunrise and sunset (zenith 90.833°), civil dawn and dusk (96°), and the morning and evening golden hour (sun elevation between −4° and 6°).
- `day_length` and its change from the day before, in minutes and seconds.
- Polar day and night return nulls. They can't happen here, but the functions stay total.

**Moon** (`src/almanac/moon.py`, Meeus chapter 49 and the mean elongation):
- `phase(at)`: an age in days, an illumination fraction, and one of 8 names (New Moon, Waxing Crescent, ...).
- `next_phases(at)`: the next new, first quarter, full and last quarter times.

**API and read model**
- Owner-only `GET /api/v1/almanac?date=` returns the sun events, day length and change, and the moon phase and next phases. The date defaults to today in `HOME_TZ`.
- `almanac.json` (schema 1) holds today and the next 7 days, published with the other read models.

**Web**
- `SkyCard.tsx`: sunrise and sunset, day length with its ± change ("+1m 12s"), golden hours, and a moon icon with phase and illumination.
- **Theme:** when the theme is `System`, `data-theme` is `night` between civil dusk and dawn, set from `almanac.json`. It is re-evaluated each minute and on `visibilitychange`. An explicit `Day`/`Night` choice wins.

**Docs:** `api-endpoints.md`, `collector.md` (`almanac.json`), and a note in `observation-store.md` that nothing is stored.

## Problem Statement & Context
No provider is needed; compute with a vetted astronomy library or NOAA solar equations. Day-length change (+/- minutes per day) matters in PNW winters.

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0022`](../../user_stories/accepted/us-0022-compute-sun-moon-daylight-and-golden-hour-locally.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Solstice day length is shortest
  Given the town point
  When the almanac is requested for each day of December
  Then December 21 or 22 has the minimum day length
```

```gherkin
Scenario: Theme follows the real sunset
  Given the local time is 10 minutes after today's civil dusk in `almanac.json`
  When the dashboard loads with `System` theme
  Then the night theme is applied
```

```gherkin
Scenario: Sun times match the NOAA calculator
  Given 2026-06-21 and 2026-12-21 at the town point
  When `GET /api/v1/almanac?date=` is called
  Then sunrise and sunset are within 2 minutes of the NOAA Solar Calculator
```

```gherkin
Scenario: Moon phases match published times
  Given the published new and full moons of January 2024
  When the next phases are computed from a day before each
  Then each is within 6 hours of the published time
```

## Mutation Testing Scope
- Target modules: `src/almanac/sun.py` and `src/almanac/moon.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- For any date at this latitude: civil dawn < sunrise < sunset < civil dusk, and the golden hours lie inside civil twilight and daylight.
- Day length changes by less than 5 minutes between consecutive days.
- Illumination is in [0, 1], the phase age is in [0, 29.53), and `next_phases` are in the future and in cycle order.

## Scope & Architectural Invariants
- Target bounded context: `almanac` (pure), with the route in `composition` and the card in `web`.
- estimated_lines: 380.
- Touched source files stay strictly under 500 lines (ADR-0002).
- Moved from group J into the Core UI group: the 48-hour chart's night shading and the day/night theme both need the sun times.


- **No library:** the NOAA equations (the Solar Calculator spreadsheet) are accurate to about a minute at mid latitudes, and Meeus' phase algorithm to minutes. That is well inside the tolerances above, so no new dependency is added (and the 7-day cooldown and exact pins are not at stake).

## Completion Evidence (2026-12-25)

Prod `almanac.json` has 8 days at the town point (`Greenbank, WA`, 48.09, -122.58): 2026-12-25 sunrise 07:59:29 PST, sunset 16:21:40 PST, day length 8 h 22 m, +19 s on the day before; the moon 95% lit. Accuracy: the NOAA calculator within 2 min (BDD), the independent `astral` library within 35 s at four latitudes, the Meeus worked examples, and the USNO January 2024 phases within 33 s. No dependency was added. Lunar terms under about 15 s over 1900-2100 were dropped as untestable equivalents. Mutation: `almanac.sun` 85%, `almanac.moon` 81%. Deployed from #45 on 2026-12-25 (the deploy job succeeded; the bundle in the site bucket contains the hero, chart, sky card, outlook and alert dialog). CI passed Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
