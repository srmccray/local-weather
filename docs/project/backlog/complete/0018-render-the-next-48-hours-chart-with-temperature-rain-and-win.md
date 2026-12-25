---
id: 'TASK-0018'
title: "Render the next-48-hours chart with temperature, rain and wind"
status: Complete
prs: ["#45"]
created: 2026-12-24
target_bc: web
target_release: M4
slice_type: feat
persona: "Quinn"
expected_lines: 400
dependencies:
  - TASK-0012
  - TASK-0017
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0005
governing_stories:
  - US-0018
mutation_scope:
  - web/src/lib/chart.ts
---

# TASK-0018: Render the next-48-hours chart with temperature, rain and wind

## Summary
A zero-dependency SVG chart of the next 48 hours from `hourly.json` (the latest NWS gridpoint vintage):
- temperature and dew-point lines
- precipitation-probability bars, with QPF labels where an hour has at least 0.01 in
- a wind and gust band with direction arrows every 3 hours
- night shading from `almanac.json` (TASK-0022)
- a "next rain" caption

**Pure logic** (`web/src/lib/chart.ts`):
- linear scales with padded, rounded domains
- path builders that skip null hours, leaving gaps rather than interpolating
- bar geometry
- night intervals from the sun events
- `nextRain(hours, zone)`:
  - "Rain likely after 3 PM" for the first hour of at least 50%
  - "Chance of rain after 3 PM" for the first of at least 30%
  - "Rain likely through 6 PM" when it is already raining
  - "No rain expected in the next 48 hours" otherwise
  - times in `HOME_TZ`, with "tomorrow" past local midnight

**Component** (`web/src/Next48.tsx`):
- **Layout:** a responsive `viewBox`, with 44 px touch targets for the scrub.
- **Keyboard:** the chart is focusable. ←/→ moves the crosshair one hour (Home/End to the ends), and an `aria-live="polite"` readout announces "3 PM: 47 °F, rain 70%, wind S 12 gusting 20 mph".
- **Pointer and touch:** pointer and touch scrub too.
- **Motion:** the crosshair is drawn with `requestAnimationFrame` only while moving, and `prefers-reduced-motion` disables the easing.
- **Units:** it uses the TASK-0017 unit toggle.

This is written fresh, not copied from movie-ranking. The few primitives (scale, path, rAF throttle) are smaller than a shared package would be.

**Docs:** `docs/how-to` dashboard notes (keyboard use of the chart).

## Problem Statement & Context
Reuse movie-ranking's SVG/rAF math primitives and motion tokens (TASK-0080, TASK-0072). Touch targets and a scrubbable crosshair must work on mobile.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0018`](../../user_stories/accepted/us-0018-render-the-next-48-hours-chart-with-temperature-ra.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Chart summarizes the next rain
  Given a forecast with 70% probability starting at 15:00 local
  When the dashboard renders
  Then the caption reads `Rain likely after 3 PM` and the bar at 15:00 is labelled 70%
```

```gherkin
Scenario: Chart is keyboard scrubbable
  Given the chart has focus
  When the user presses the right arrow
  Then the crosshair advances one hour and the readout is announced
```

```gherkin
Scenario: Night is shaded from the real sun times
  Given `almanac.json` with sunset at 16:20 and sunrise at 07:57
  When the chart renders
  Then the shaded band runs from 16:20 to 07:57 the next morning
```

## Mutation Testing Scope
- Web logic in `web/src/lib/chart.ts`, covered by Vitest boundary tables (`nextRain` thresholds, null gaps, night intervals). Mutmut covers Python only (ADR-0009).

## Hypothesis Invariant Properties
- The scales map their domain ends to the range ends, and null hours never produce path points.

## Scope & Architectural Invariants
- Target: `web` only.
- estimated_lines: 400.
- Touched source files stay strictly under 500 lines (ADR-0002).
- Depends on TASK-0022 for the night shading, so it is built after it in this group.


- **`hourly.json`** (verified in prod, 2026-12-25) carries 48 hours of `temperature_c`, `dewpoint_c`, `precip_probability_pct`, `precip_mm`, `wind_speed_ms`, `wind_gust_ms`, `wind_dir_deg` and `sky_cover_pct`.

## Completion Evidence (2026-12-25)

The chart reads `hourly.json` and `almanac.json`. It scrubs by keyboard as an ARIA slider with a polite live readout, verified in Playwright on both devices (the slider is at least 44 px tall). Pointer and touch scrub too, with the crosshair easing on rAF only while it moves. `fast-check` was not added: the generative checks are seeded Vitest loops, so no new dependency. Mutmut covers Python only, so `lib/chart.ts` relies on boundary tables. Deployed from #45 on 2026-12-25 (the deploy job succeeded; the bundle in the site bucket contains the hero, chart, sky card, outlook and alert dialog). CI passed Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
