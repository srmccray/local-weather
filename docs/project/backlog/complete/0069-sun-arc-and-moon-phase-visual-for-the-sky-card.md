---
id: 'TASK-0069'
title: "Sun-arc and moon-phase visual for the sky card"
status: Complete
prs: ["#66"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 240
dependencies:
  - SPIKE-0060
  - TASK-0062
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0069
mutation_scope: []
---

# TASK-0069: Sun-arc and moon-phase visual for the sky card

## Summary
The Sky card's text gains a visual:
- **Sun arc.** A half-ellipse from sunrise to sunset with the sun's current position, civil twilight as soft ends, and golden-hour segments in `--sky-dusk`. "8 h 22 min, 21 s longer than yesterday" stays as text.
- **Moon.** The moon drawn at its illuminated fraction and waxing or waning side, as an SVG terminator path from `almanac.json`.
- **Accessibility.** Both are `role="img"` with a full text label. The sun eases along the arc on first view only.

**Design decisions (refined 2026-12-25):**
- **Arc.** A half-ellipse spanning the card width. The x position is `(t - sunrise) / (sunset - sunrise)` and y follows the ellipse. Before sunrise or after sunset the sun sits below the horizon line at the ends, labelled "Sun rises in 1 h 10 min".
- **Segments.** Civil twilight and golden-hour segments use `--sky-dawn` and `--sky-dusk`.
- **Moon.** The illuminated area is two arcs: the limb semicircle plus an elliptical terminator with x radius `|1 - 2f| * r`, on the waxing or waning side.
- **Labels.** `role="img"`, with labels such as "Sun 62% through the day; sets 4:19 PM" and "Waxing gibbous, 92% lit".

**Touches:** `SkyCard.tsx`, new `sky/SunArc.tsx`, `sky/arc.ts` (pure: the arc position for a time between sunrise and sunset), `MoonIcon.tsx` extended to `sky/MoonPhase.tsx` (a terminator path from the illuminated fraction and waxing flag), `styles/sky.css`, tests `sky/arc.test.ts` and `SkyCard.test.tsx`.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0069`](../../user_stories/accepted/us-0069-sun-arc-and-moon-phase-visual-for-the-sky-card.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: The sun sits where it is
  Given fixtures at 10:00 on Dec 25
  When the sky card renders
  Then the sun marker is at the arc position for 10:00 and the label states the time to sunset
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 240 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C8.

## Completion Evidence (2026-12-26)

Shipped in #66 (commit `feat(web): draw the sun's arc and the moon's phase on the Sky card`).

- **Sun arc.** The sun sits at its daylight fraction on a half-ellipse, with civil twilight extending the horizon and golden hours in `--sky-dusk`.
- **Labels.** It is a `role="img"` with a label such as "Sun 24% through the day; sets 4:21 PM, in 6 h 21 min". Before sunrise it reads "Sun rises in 1 h 10 min, at 7:59 AM".
- **Motion.** The sun eases along the arc on first view only, and never under reduced motion.
- **Moon.** It is drawn from the lit fraction and the waxing or waning side, labelled "Waxing Gibbous, 92% lit".
- **Tests.** Vitest covers the scenario at 10:00 on Dec 25 (fraction 121/502 and the sunset label), the arc and segment geometry, spoken durations, and the moon's lit share at 0 to 100%. `e2e/sky.spec.ts` checks the sun's place and the countdown before sunrise, with axe in day and night.

This also fixes a bug: the old moon icon drew the lit part in ink, so a 92% moon looked black in the day theme. New `--moon-lit` and `--moon-shadow` tokens are tested at 3:1.
