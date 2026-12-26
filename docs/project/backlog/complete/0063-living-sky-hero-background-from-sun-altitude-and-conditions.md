---
id: 'TASK-0063'
title: "Living-sky hero background from sun altitude and conditions"
status: Complete
prs: ["#63"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 280
dependencies:
  - SPIKE-0060
  - TASK-0062
  - TASK-0067
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0063
mutation_scope: []
---

# TASK-0063: Living-sky hero background from sun altitude and conditions

## Summary
The hero sits on a sky gradient computed, not painted:
- **Sun altitude.** It comes from `almanac.json`'s solar times, interpolated across the dawn, day, dusk and night stops. A pure `skyStops(now, sun)` returns two OKLCH stops.
- **Conditions.** `now.json` tints those stops: cloud cover desaturates them, rain cools and darkens them, and fog lifts them toward grey.
- **Change.** The gradient cross-fades over `--motion-drift` when the stops change (an observation or theme change), and is static otherwise.
- **Optional particles.** A light rain or snow layer, a CSS-only repeating gradient that translates slowly. It shows only with `prefers-reduced-motion: no-preference`, only when it is raining or snowing now, and it pauses when the tab is hidden.
- **Contrast.** Text sits on a scrim token, and an e2e test samples both gradient endpoints for each sky state against the hero text.

**Design decisions (refined 2026-12-25):**
- **Inputs.** Solar times come from `useTheme().almanac` (already loaded). Conditions come from the primary station's `description` and the first `hourly.json` hour's `sky_cover_pct`, `precip_mm` and `precip_probability_pct`.
- **Output.** Two OKLCH stops, set as `--hero-sky-top` and `--hero-sky-bottom` on the hero. `@property` registrations make them interpolate over `--motion-drift`.
- **Scrim.** Hero text sits on `--hero-scrim`, a translucent surface. The e2e test samples the hero's computed background at both stops for dawn, noon, dusk, night and rain, and checks the text colour against each at 4.5:1 with `lib/color.ts`.
- **Rain and snow layer.** A pseudo-element with a repeating linear gradient, translated with `@keyframes` over 6 s. It exists only under `(prefers-reduced-motion: no-preference)`, while raining or snowing now, and while `document.visibilityState` is `visible`, via a `data-precip` attribute that the hero clears when hidden.

**Touches:** new `lib/sky.ts` (`skyStops(now, sun, conditions)`, pure), `Hero.tsx`, `styles/hero.css`, new `lib/sky.test.ts`, `e2e/hero.spec.ts` (new).

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0063`](../../user_stories/accepted/us-0063-living-sky-hero-background-from-sun-altitude-and-c.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: The sky follows the sun
  Given fixtures at dawn, midday, dusk and night
  When the hero renders
  Then its background stops match skyStops for each time and the hero text stays AA
```

```gherkin
Scenario: Rain shows, then stills under reduced motion
  Given it is raining now
  When the hero renders with no motion preference, then with reduce
  Then the rain layer animates in the first case and is absent in the second
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 280 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C2.

## Completion Evidence (2026-12-26)

Shipped in #63 (commit `feat(web): paint the hero with a sky that follows the sun and the weather`).

- **Sky stops.** `lib/sky.ts` computes the hero's sky from the almanac: civil dawn, sunrise and 90 minutes after, mirrored at dusk. Cover, precipitation and fog then tint it. `lib/sky.test.ts` sweeps the day and checks that the hero's text keeps 4.5:1 contrast at every stop in both themes.
- **Rendering.** The hero sets the stops as registered custom properties (`@property`), so a phase change glides. A rain layer falls only while the tab is visible and motion is welcome.
- **e2e.** `e2e/hero.spec.ts` checks dawn, day, dusk and night, rain with motion on and off, and a dry sky. axe passes in each.
