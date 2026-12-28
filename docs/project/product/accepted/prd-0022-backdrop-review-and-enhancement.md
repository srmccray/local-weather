---
id: '0022'
title: Backdrop Review and Enhancement
status: Accepted
created: 2026-12-28
target_persona: Quinn
component: web
---

# PRD-0022 — Backdrop Review and Enhancement

## Who this is for

- **Quinn**: picked a backdrop and saw no change, so the feature looks broken.
- **Wren**: wants the page to feel like the weather outside, without losing legibility.

## What the person cannot do today

An evaluation on 2026-12-28 (e2e fixtures, 412 × 915 and 1280 × 800, day and night) found that every layer renders, but only Tideline is faintly visible:

- **Live sky is invisible.** Its auras take the hero's sky colours, which on the fixture's overcast day are a near-grey `oklch(0.87 0.009 240)` on a `oklch(0.97 0.007 80)` page. At night they are `oklch(0.18 …)` on a `oklch(0.17 …)` page. At 25 % opacity the difference cannot be seen.
- **Seasons is barely visible.** Winter slate (chroma 0.027) at 25 % opacity.
- **Tideline is faint.** It uses the stronger `--water-2` and `--water-3`, but it sits in the bottom 18 vh, which the cards mostly cover.
- **Little of the page is open.** Opaque cards cover the page, so the backdrop shows only in the gutters: 34 % of the screen on desktop and 77 % on a phone, much of that under the sticky header.
- **The tests could not catch it.** The Group T specs check that each layer exists, is decorative, passes axe and does not move under reduced motion. Nothing measures whether it can be seen.

## What good looks like

1. **Visible, but quiet.** Every backdrop is perceptibly different from Minimal in both themes and in every sky phase, season and tide, measured by colour difference in the open gutters. Text contrast is unchanged.
2. **Each theme earns its place.** After the spike, each of Live sky, Seasons and Tideline either has a distinct, recognisable look or is dropped.
3. **Measured, not assumed.** An e2e check samples screenshot pixels in the gutters and asserts the backdrop differs from Minimal by a minimum colour difference.
4. **Within the budgets.** The TASK-0073 lab budget, the motion lint, reduced motion and the CSP all still hold.

## Options to research

- **A colour floor.** Derive the aura colours from the sky, but keep at least a minimum OKLCH difference from the page (for example a lightness shift of 0.06 or chroma of 0.06), and raise the opacity in dark mode. A Vitest property over every sky phase, condition and season checks the floor. This is the smallest change.
- **Show the backdrop through the cards.** Translucent cards (about 85–92 % opacity) with `backdrop-filter: blur()`, like Apple Weather's frosted panels. It needs a contrast test against the worst-case backdrop, and a check of the blur's cost on mid-range phones, with an opaque fallback.
- **A sky band.** Paint the backdrop as a full-strength band behind the header and the hero (the top 40–50 vh), fading into the page. That is where Apple Weather, Carrot and Flowx put their sky, and the cards do not cover it.
- **Live sky as a real sky.** A top-to-bottom gradient like the hero's, the sun or moon on its arc by time of day, stars after astronomical dusk scaled by the moon phase, and cloud density from the forecast's cloud cover.
- **Weather motion.** A sparse layer of rain streaks, snowflakes or fog drift by the current condition, using CSS transforms or one `<canvas>`, capped in count, paused while hidden and absent under reduced motion. No lightning flashes (WCAG 2.3.1).
- **Tideline from the sea.** Taller waves whose amplitude follows the marine wave height and whose speed follows the wind, with the water level line labelled at the edge, and colour from the sea temperature.
- **Seasons with motifs.** Sparse, slow seasonal shapes (spring blossom, autumn leaves, winter frost at the edges) instead of a tint alone, or a palette driven by day length.
- **Fewer, better themes.** If the spike finds one strong backdrop, ship it and drop the rest.

## What this does not do

- Lower any text contrast or put text on the backdrop.
- Add an image or a third-party fetch (the CSP stays as it is).

## Checkable Outcomes

1. For each backdrop, in both themes, the mean colour difference between its gutter pixels and Minimal's is at least a ΔE (OKLab) threshold set by the spike, on the e2e fixtures and on clear, cloudy and night fixtures.
2. axe passes, and the token contrast tests are unchanged.
3. LCP, CLS and long tasks stay within the TASK-0073 lab budget with each backdrop, and `document.getAnimations()` is empty under reduced motion.

## Linked User Stories

- [`US-0101`: See the backdrop I chose](../../user_stories/accepted/us-0101-see-the-backdrop-i-chose.md)
- [`US-0102`: See the backdrop through the cards](../../user_stories/accepted/us-0102-see-the-backdrop-through-the-cards.md)
- [`US-0103`: See the season as a landscape](../../user_stories/accepted/us-0103-see-the-season-as-a-landscape.md)
- [`US-0104`: See the sea state in the waves](../../user_stories/accepted/us-0104-see-the-sea-state-in-the-waves.md)
- [`US-0105`: See stars and falling weather in the sky](../../user_stories/accepted/us-0105-see-stars-and-falling-weather-in-the-sky.md)

## Candidate Slices (filed on acceptance, 2026-12-28)

SPIKE-0100 measured every backdrop and graduated into ADR-0032 and TASK-0101 to TASK-0105 (Group V). All three themes stay, each with its own subject: the sky, the land and the sea. The ΔE threshold for Outcome 1 is set as at least 10 % of the screen differing by more than 0.02 in OKLab.

### As proposed

- **SPIKE: backdrop evaluation and options** (spike): prototype the colour floor, the sky band and translucent cards on the fixtures. Measure ΔE, contrast and lab performance for each. Survey how Apple Weather, Carrot, Flowx and Windy treat the background. Recommend which themes to keep and how, and write an ADR amending ADR-0031.
- **Add a visibility check to the backdrop specs** (task): sample gutter pixels against Minimal.
- **Apply the recommended treatment to each kept theme** (task group): from the spike.
