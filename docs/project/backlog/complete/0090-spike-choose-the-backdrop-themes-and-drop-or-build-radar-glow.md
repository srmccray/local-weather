---
id: SPIKE-0090
title: 'SPIKE: Choose the backdrop themes, and drop or build Radar glow'
status: Graduated
prs: ["#85"]
dependencies: []
governing_adrs:
- ADR-0016
- ADR-0027
governing_prds:
- PRD-0014
governing_stories: []
target_bc: web
target_release: M13
hypothesis: A single fixed, decorative layer behind opaque cards can carry the sky, the season and the tide with transform- and opacity-only motion, inside the performance budget and the CSP, without lowering any text contrast.
timebox: 1d
persona: Quinn
slice_type: spike
---

# SPIKE-0090: Choose the backdrop themes, and drop or build Radar glow

## Hypothesis
A single fixed, decorative layer behind opaque cards can carry the sky, the season and the tide. Its motion uses transform and opacity only. It stays inside the performance budget and the CSP, and lowers no text contrast.

## Method (timebox 1 day, 2026-12-28)
1. **Reference.** Read movie-ranking-v2's `AmbientBackdrop` and `useBackdropTheme`. It is one `aria-hidden` layer with a class per theme, and the choice is saved in `localStorage` and offered as swatches in the profile menu. Keep the pattern, not the look: Tideline has its own identity (ADR-0027).
2. **Inputs already held.** `lib/sky.ts` (sun-phase stops and condition tints for the hero), `tides.json` (extremes and the latest level), the almanac days, and the motion and colour tokens.
3. **Text on the page.** List what text is not inside a card: section titles, the section nav, the header and the footer.
4. **Radar glow.** Check the CSP, cost, terms and value of a blurred radar wash.
5. **Budget.** Check what the motion lint and TASK-0073's lab budget allow.

## Findings
- **One layer.** A `position: fixed; inset: 0; z-index: -1; pointer-events: none; contain: strict` element behind `#main`. It is out of flow, so CLS cannot move. Only its children animate, and only `transform` and `opacity`, so the compositor does the work and the motion lint passes.
- **Live sky.** Three radial auras coloured from the hero's own stops (`sunStops` and `tint` in `lib/sky.ts`), at an opacity of at most 0.35 in dark and 0.25 in light. They drift by `translate` over 120–180 s. The page and hero then share one sky.
- **Seasons.** Four anchor palettes (winter slate on Dec 21, spring green on Mar 20, summer gold on Jun 21, autumn rust on Sep 22), mixed in LCH by day of year and blended 30 % toward the current sun phase. The anchors become tokens in `tokens.css`, so the tokens test covers them.
- **Tideline.** Three layered SVG waves along the bottom 18 vh of the viewport:
  - The baseline is the current predicted height, interpolated between the surrounding extremes in `tides.json` and normalised to the day's low and high. It is applied as `translateY`.
  - The waves drift by `translateX` over 40–90 s.
  - The water level is redrawn when `tides.json` refreshes, so the tide rises and falls over the day without a continuous animation.
- **Text outside cards.** Section titles, the section nav, the header and the footer would sit on the backdrop. They get a page-coloured plate (`color-mix` of `--surface-page` at 88 %), so their contrast does not depend on the backdrop. axe runs with every backdrop in both themes.
- **Radar glow: dropped.**
  - **Not local.** At RainViewer's zoom cap of 7, one tile spans about 300 km, so a blurred wash shows regional rain, not Greenbank's.
  - **Cost and terms.** It would add a third-party image fetch to every page view. RainViewer's free tier is personal-use only, and its attribution belongs beside the imagery, not behind the page.
  - **Already shown.** The radar card shows the same data, legibly.
- **Reduced motion and data.** Every keyframe sits inside `@media (prefers-reduced-motion: no-preference)`, so under `reduce`, `document.getAnimations()` is empty. Minimal is the default on first visit, and also when `prefers-reduced-data: reduce` matches. An explicit choice still wins.
- **Hidden tabs.** Animations pause while the tab is hidden (`animation-play-state: paused` from the existing page-visibility hook).

## Decision
Graduated into [ADR-0031](../../adrs/accepted/adr-0031-ambient-backdrop-layer-and-themes.md), and into TASK-0091 to TASK-0093 (Group T):

| Slice | What | Task |
|---|---|---|
| T1 | `AmbientBackdrop`, `useBackdrop` (`localStorage`), the profile-menu picker, Minimal, the text plates, and Live sky | TASK-0091 |
| T2 | Seasons | TASK-0092 |
| T3 | Tideline | TASK-0093 |
| — | Radar glow: dropped | — |

## Sources
- movie-ranking-v2 `web/src/components/AmbientBackdrop.tsx` and `web/src/hooks/useBackdropTheme.ts` (the pattern).
- RainViewer, [Weather Maps API](https://www.rainviewer.com/api/weather-maps-api.html): maximum zoom 7, personal and educational use, attribution required.
