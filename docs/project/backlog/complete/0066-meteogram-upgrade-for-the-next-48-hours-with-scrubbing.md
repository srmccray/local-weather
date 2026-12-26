---
id: 'TASK-0066'
title: "Meteogram upgrade for the next 48 hours, with scrubbing"
status: Complete
prs: ["#66"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 380
dependencies:
  - SPIKE-0060
  - TASK-0062
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0066
mutation_scope: []
---

# TASK-0066: Meteogram upgrade for the next 48 hours, with scrubbing

## Summary
The 48-hour chart becomes a proper meteogram, following meteoblue and NWS practice:
- **Daylight bands.** Day and night are shaded from the almanac.
- **Temperature.** A filled area under the curve, plus a dashed feels-like line.
- **Rain.** Hourly bars coloured by intensity (`--water-*`), with PoP as a thin line on a second axis.
- **Wind.** A row of direction arrows sized by speed, with gust ticks.
- **Now marker.** A vertical line at the current hour.
- **Scrubbing.** Pointer drag or arrow keys move a crosshair, and a readout (time, temperature, rain, wind) updates in a live region at a polite rate.
- **Data table.** It stays available ("Show as table").

Everything is still hand-made SVG (ADR-0016).

**Design decisions (refined 2026-12-25):**
- **Rows.** Temperature (area plus line, with dashed feels-like), rain (bars by intensity: < 0.5, < 2.5, < 7.5 and ≥ 7.5 mm/h on `--water-1..4`; PoP as a line on the right axis) and wind (an arrow every 3 h, rotated to the direction and scaled by speed, with a gust tick).
- **Daylight.** Bands from almanac civil dusk and dawn, behind everything.
- **Scrub.** The chart is `role="application"`-free. It is a focusable `svg` group with `aria-describedby` pointing to the readout. Left and right move one hour, PageUp and PageDown six, and Home and End the ends. Pointer drag snaps to hours. The readout is an `aria-live="polite"` region, throttled to one update per 500 ms.
- **Width.** It keeps the current chart width and wraps under 400 px by thinning the axis labels.
- **Table.** "Show as table" is a `<details>` disclosure holding the existing data table.

**Touches:** `Next48.tsx` split into `meteogram/Meteogram.tsx`, `meteogram/layout.ts` (pure scales, bands and arrow geometry), `meteogram/useScrub.ts`, `meteogram/MeteogramTable.tsx`; `lib/chart.ts` (bands helper), `styles/chart.css`, tests `meteogram/layout.test.ts`, `Next48.test.tsx`, `e2e/next48.spec.ts`.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0066`](../../user_stories/accepted/us-0066-meteogram-upgrade-for-the-next-48-hours-with-scrub.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Scrub the forecast by keyboard
  Given the meteogram has focus
  When the owner presses the right arrow six times
  Then the readout shows the forecast six hours ahead
```

```gherkin
Scenario: Night is shaded
  Given fixtures spanning dusk and dawn
  When the meteogram renders
  Then the shaded band runs from civil dusk to civil dawn
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 380 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C5.

## Completion Evidence (2026-12-26)

Shipped in #66 (commit `feat(web): turn the 48-hour chart into a scrubbable meteogram`). The deploy succeeded at 2446112, and unsigned requests still answer `302` for `/` and `/sw.js` and `401` for `/data/now.json`.

- **Rows.** Temperature is an area with a dashed feels-like line. Rain bars are coloured by intensity (`--water-1..4` at 0.5, 2.5 and 7.5 mm/h), with chance as a line on a right-hand axis. Wind arrows come every 3 h, scaled by speed, with gust ticks.
- **Icons.** Condition icons from `conditionFromHour` sit over every third hour. These were deferred from TASK-0067.
- **Night and now.** Night is shaded from civil dusk to civil dawn, and a dashed line marks now.
- **Scrubbing.** Arrow keys move an hour, PageUp/PageDown six, Home/End to the ends. Pointer drags are announced in a polite live region at most every 500 ms; keyboard moves are announced by the slider's `aria-valuetext`.
- **Table.** "Show as table" lists every hour.
- **Tests.** The geometry is pure (`meteogram/layout.ts`) and covered by Vitest boundary tables. `e2e/next48.spec.ts` covers the following, with axe in day and night:
  - Six right-arrow presses move the readout six hours ahead.
  - The night band starts at the fixture's civil dusk.
  - A drag is announced and settles where it stopped.

Deviation: the meteogram is a `role="slider"` (kept from TASK-0018) rather than a bare focusable group, because the slider gives screen readers the value on every key press.

CI found that the e2e computed its expected hour in the machine's zone; it now uses the site zone, and the suite passes under `TZ=UTC`.
