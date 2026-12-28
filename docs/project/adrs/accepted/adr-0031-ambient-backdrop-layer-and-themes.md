# ADR-0031: Ambient Backdrop Layer and Themes

## Status
Accepted

## Date
2026-12-28

## Context
PRD-0014 asks for a whole-page backdrop that feels like Greenbank now, with a choice of mood, from calm to vivid to none. [SPIKE-0090](../../backlog/complete/0090-spike-choose-the-backdrop-themes-and-drop-or-build-radar-glow.md) followed movie-ranking-v2's layer-and-picker pattern under Tideline's own identity (ADR-0027). The site's CSP (TASK-0053), motion lint and performance budget (TASK-0073) all apply.

## Decision
1. **One layer.** `AmbientBackdrop` is a fixed, `aria-hidden`, `pointer-events: none`, `contain: strict` element behind `#main`. Only its children move, and only by `transform` and `opacity`.
2. **The choice.** `useBackdrop` stores `live-sky`, `seasons`, `tideline` or `minimal` in `localStorage` under `lw_backdrop`. It defaults to `minimal` on first visit and whenever `prefers-reduced-data: reduce` matches, unless a choice is saved. The picker is a radio group of swatches in the profile menu.
3. **Text plates.** Section titles, the section nav, the header and the footer sit on a page-coloured plate, so no text sits directly on the backdrop. Cards stay opaque.
4. **Live sky.** Three radial auras from `lib/sky.ts` stops and tints, at an opacity of at most 0.35 (dark) and 0.25 (light), drifting over 120–180 s.
5. **Seasons.** Four anchor tokens (Dec 21 slate, Mar 20 green, Jun 21 gold, Sep 22 rust), mixed in LCH by day of year and blended 30 % toward the sun phase.
6. **Tideline.** Three SVG wave layers in the bottom 18 vh. The baseline is the current predicted height, normalised to the day's range and applied by `translateY`. The waves drift by `translateX` over 40–90 s.
7. **Motion rules.** Keyframes exist only under `prefers-reduced-motion: no-preference`, and pause while the tab is hidden.
8. **Radar glow** is not built.

## Consequences
- The page and hero share one sky, and the tide and season show without new data, new origins or images.
- Each theme needs axe in both themes, `getAnimations()` empty under reduced motion, and the lab budget unchanged.
