---
id: 'TASK-0067'
title: "A hand-drawn SVG condition icon set with day and night variants"
status: Complete
prs: ["#63"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 260
dependencies:
  - SPIKE-0060
  - TASK-0062
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0067
mutation_scope: []
---

# TASK-0067: A hand-drawn SVG condition icon set with day and night variants

## Summary
A small, consistent icon set, hand-made SVG with a 24 px grid and a 1.75 px stroke drawn in `currentColor`:
- **Conditions:** clear (sun or moon), partly cloudy (day and night), cloudy, fog, drizzle, rain, heavy rain, showers, thunder, snow, sleet and wind.
- **Mapping.** One `conditionIcon(nwsIconOrCode, isNight)` mapping covers NWS icon URLs and Open-Meteo WMO codes. It is pure and tested on every code in the fixtures.
- **Where.** The icons replace the outlook's emoji or glyphs, and are added to the hero and the meteogram.
- **Motion.** Under no motion preference, the sun's rays turn slowly and rain falls in a three-frame loop over `--motion-drift`. Under reduce, they are static.

**Design decisions (refined 2026-12-25):**
- **Names.** `WeatherIconName` gains the three new names. `api/readModels.ts` and the Python icon mapping (`daily.json`) gain `drizzle` and `heavy-rain` when the NWS short forecast says so; unknown strings fall back to `cloudy`.
- **Hero mapping.** `conditionFromText` maps NWS `textDescription` phrases ("Light Rain", "Mostly Cloudy", "Fog/Mist", "Thunderstorm" and so on), exhaustively tested against every description in the recorded fixtures.
- **Motion.** In `icons.css`, `.icon-sun` rotates over 60 s and `.icon-drop` falls in a 3-step loop over 1.6 s, both only under `no-preference`. Icons are `aria-hidden` with the text beside them.

**Touches:** `icons/WeatherIcon.tsx` (adds `drizzle`, `heavy-rain`, `sleet`, and night variants for `partly` and `showers`), new `lib/conditions.ts` (`conditionFromText(description)`, `conditionFromHour(hour)`, pure), `Hero.tsx` (an icon beside the description), `Outlook.tsx`, `meteogram` (an icon every 3 h), `styles/icons.css` (new), `lib/conditions.test.ts`.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0067`](../../user_stories/accepted/us-0067-a-hand-drawn-svg-condition-icon-set-with-day-and-n.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Every condition has an icon
  Given every NWS icon and WMO code in the fixtures
  When conditionIcon maps them for day and night
  Then each maps to a named icon and none falls back to unknown
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 260 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C6.

## Completion Evidence (2026-12-26)

Shipped in #63 (commit `feat: draw weather icons for drizzle, heavy rain and sleet, and show one in the hero`). The deploy succeeded at a3456f7.

- **One vocabulary.** `forecasts/periods.py` now has 12 icon names, adding drizzle, heavy-rain and sleet. `tests/fixtures/icon_cases.json` is shared by pytest (`tests/test_forecast_periods_properties.py`, which also checks that every name is reachable) and Vitest (`web/src/lib/conditions.test.ts`), so the collector and the web agree on every case.
- **Hourly mapping.** `lib/conditions.ts` maps an hour to a condition (`conditionFromHour`): precipitation, chance, temperature for snow and sleet, and sky cover.
- **Glyphs.** `WeatherIcon` draws the three new glyphs and switches to night variants. The hero shows the current condition's icon, with night taken from the almanac.
- **Motion.** Ambient motion (the sun turning, drops falling) runs only under `prefers-reduced-motion: no-preference`.

Deviation: the 3-hourly icons on the meteogram move to TASK-0066, which redraws that chart.
