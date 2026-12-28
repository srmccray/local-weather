---
id: '0014'
title: Ambient Weather Backdrops
status: Accepted
created: 2026-12-27
target_persona: Quinn
component: web
---

# PRD-0014 — Ambient Weather Backdrops

## Who this is for

- **Quinn**: wants the whole page, not just the hero, to feel like Greenbank right now.
- **Wren**: wants a choice of mood, from calm to vivid to none.

## What the person cannot do today

- Only the hero card carries a living sky (TASK-0063). The page behind the cards is a flat driftwood colour.
- There is no choice of look beyond day and night.

## What good looks like

This follows movie-ranking-v2's ambient backdrop: a fixed, decorative layer behind the content, chosen from the profile menu and saved per device. Its colours drift slowly from live data, just as movie-ranking-v2's "Genre Aura" follows the mood of recent watches. Here the mood comes from the sky, the tide and the season. Candidate themes:

1. **Live sky**: the hero's sky stops extended to the full page as two or three soft radial auras that drift over minutes and follow the sun phase and conditions.
2. **Tideline**: slow, layered waves along the bottom of the viewport whose height follows the current tide, rising and falling over the day.
3. **Seasons**: a palette for the week of the year (winter slate, spring greens, summer gold, autumn rust), blended with the conditions.
4. **Radar glow**: the latest radar frame, heavily blurred and tinted, as a faint wash (only if the CSP and performance allow).
5. **Minimal**: today's flat page.

## What this does not do

- Photography, or images from outside the site (CSP, ADR-0016).
- Any change to card contrast. Cards stay opaque, and text never sits directly on the backdrop.

## Checkable Outcomes

1. The choice persists across reloads on the same device. Minimal is the default under reduced data (`prefers-reduced-data`) and on first visit.
2. Under `prefers-reduced-motion: reduce` every backdrop is static, so `document.getAnimations()` is empty.
3. Motion is compositor-only (transform and opacity, so the motion lint passes). The performance budget holds, with no long task over 200 ms and CLS unchanged.
4. axe passes in day and night with every backdrop, and the tokens test covers any new colours.

## Linked User Stories

- [`US-0091`: Choose a backdrop that stays chosen](../../user_stories/accepted/us-0091-choose-a-backdrop-that-stays-chosen.md)
- [`US-0092`: See the season in the page](../../user_stories/accepted/us-0092-see-the-season-in-the-page.md)
- [`US-0093`: See the tide behind the page](../../user_stories/accepted/us-0093-see-the-tide-behind-the-page.md)

## Candidate Slices (filed on acceptance, 2026-12-28)

SPIKE-0090 graduated these into TASK-0091 to TASK-0093 and ADR-0031. Radar glow is dropped:

- **Not local.** One zoom-7 tile spans about 300 km.
- **Cost.** It would add a third-party fetch to every view.
- **Terms.** RainViewer's attribution belongs beside its imagery.

Live sky ships with the layer and picker, so the picker is useful from its first task.

### As proposed

- **Backdrop layer and picker** (task): `AmbientBackdrop` and `useBackdrop` (saved in `localStorage`), with a picker of swatches in the profile menu, and Minimal as the default.
- **Live sky and Seasons themes** (task): drifting auras from `lib/sky.ts` stops and a week-of-year palette, with slow keyframes paused when the tab is hidden.
- **Tideline theme** (task): layered SVG waves whose baseline follows `tides.json` height, transformed only.
- **SPIKE: Radar glow feasibility** (spike): CSP, cost and contrast of a blurred radar wash; build it or drop it.
