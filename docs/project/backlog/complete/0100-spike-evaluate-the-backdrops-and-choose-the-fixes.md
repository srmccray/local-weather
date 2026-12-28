---
id: SPIKE-0100
title: 'SPIKE: Evaluate the backdrops and choose the fixes'
status: Graduated
prs: ["#93"]
dependencies: []
governing_adrs:
- ADR-0031
- ADR-0027
- ADR-0016
governing_prds:
- PRD-0022
governing_stories: []
target_bc: web
target_release: M15
hypothesis: Each backdrop can be made plainly visible in both themes, on a phone and a desktop, without lowering text contrast or leaving the TASK-0073 lab budget, and each can have its own look.
timebox: 1d
persona: Quinn
slice_type: spike
---

# SPIKE-0100: Evaluate the backdrops and choose the fixes

## Hypothesis
Each backdrop can be made plainly visible in both themes, on a phone and a desktop. Text contrast stays where it is, the TASK-0073 lab budget holds, and each theme gets a look of its own.

## Method (timebox 1 day, 2026-12-28)
1. **Capture.** Throwaway Playwright specs (not committed) loaded the e2e fixtures with each backdrop:
   - phone (412 × 915) and desktop (1280 × 800)
   - an overcast day, a clear day and a night
   - reduced motion on, so each frame is still and two screenshots compare
2. **Measure.** For each screenshot, against Minimal's at the same size and data:
   - **Visible share:** the share of the screen where the colour differs by more than 0.02 in OKLab, about one just-noticeable difference.
   - **Mean difference:** in the open gaps between cards, and inside cards.
   - **Text contrast:** the 5th-percentile contrast of body text against the pixels inside each card.
   - **axe:** `color-contrast` with every backdrop.
3. **Prototype.** CSS and DOM injected into the running page (with the CSP's dev nonce):
   - a colour floor
   - a top sky band
   - a full-height sky gradient
   - translucent, blurred cards
   - taller Tideline waves
   - a seasonal hill silhouette
4. **Budget.** The production build on a throttled Pixel 7 (`perf.spec.ts`, the `pwa` project), with Minimal and with the gradient plus translucent cards.
5. **Peers.** How Apple Weather, Google's Pixel Weather, Carrot, Flowx and Windy treat the space behind their content.

## Findings

### Today: only Tideline shows, and only faintly
The visible share is the part of the screen that differs from Minimal by more than one just-noticeable difference:

| Backdrop | Desktop, day | Desktop, night | Phone, day | Phone, night |
|---|---|---|---|---|
| Live sky | 0–1 % | 0 % | 0 % | 0 % |
| Seasons | 8–9 % | 10 % | 4 % | 6 % |
| Tideline | 7 % | 7 % | 2 % | 2 % |

The causes:
- **Live sky copies the hero.** The hero's sky stops stay within about 0.07 of the card's lightness, so hero text keeps AA without a scrim. Clouds then drain their chroma: 100 % cover keeps a quarter of it. On the overcast fixture the light-theme aura is `oklch(0.87 0.009 240)` on a `0.972` page. At night it is `0.18` on a `0.17` page. Three radial auras at 25–35 % opacity then fade it further.
- **Seasons is nearly grey in December.** The winter anchor has a chroma of 0.03, at the same 25 % opacity.
- **Tideline is hidden.** Its water tokens are strong, but it sits in the bottom 18 vh, mostly behind cards.
- **The cards cover the page.** Opaque cards leave 34 % of a desktop screen and 23 % of a phone screen open, and much of that is under the sticky header.
- **The tests check the wrong thing.** The Group T specs check that the layer exists and is decorative, that axe passes and that nothing moves under reduced motion. Nothing checks that it can be seen.

### What each option buys
Mean difference in the open gaps, × 100, desktop, against Minimal:

| Option | Live sky, day | Live sky, night | Seasons, day | Tideline, day |
|---|---|---|---|---|
| Today | 0.2 | 0.1 | 0.4 | 1.0 |
| Colour floor, auras at 0.5 | 0.6 | 4.0 | 0.8 | — |
| Top band only | 0.5 | 3.0 | 0.7 | — |
| Full-height gradient with the floor | 4.6 | — | 5.6 | — |
| Waves at 40 vh, opacity 0.4–0.6 | — | — | — | 3.1 |
| Hill silhouette in the season colour | — | — | 15.6 | — |

These are the findings behind those numbers:
- **A gradient beats auras.** Three radial auras fade into the page before they reach the gaps the cards leave. A vertical gradient puts colour in every gap.
- **The floor matters at night.** The hero's dark stops sit 0.03 above the page, so the floor alone takes night from invisible to clear.
- **A band alone is not enough.** On a phone the header and the hero fill the top of the first screen, so a band behind them is mostly covered.
- **Shapes read better than tints.** The hill and the taller waves give the strongest difference, because an edge is easier to see than a shade.

### Translucent cards
- **What it is.** Cards at 84 % of `--surface-card` with `backdrop-filter: blur(12px)`, the way Apple's materials let content sit over a scene.
- **What it adds.** A difference inside the cards, about 1–4 × 100 by day and 1–6 at night, against near 0 for opaque cards. On a phone, cards fill most of the screen, so this is where the backdrop has to show.
- **What it costs in contrast.** Text contrast barely moves. At the 5th percentile, light-theme body text is 13.7–15.9:1 against 16.2:1 on an opaque card, and dark is 12.0–15.0:1 against 14.9:1. axe finds no new contrast failure. The blur is what keeps the wave and hill edges from showing behind text.
- **What it costs in speed.** LCP was 1164–1308 ms against 1060–1188 ms for Minimal, CLS 0.020 and long tasks at most 79 ms, all within budget.

### The CLS flake on main
- **What happened.** `perf.spec.ts` failed once on #92's CI with CLS 0.231, and once locally on Minimal (0.247).
- **Not the backdrop.** Twelve logged runs gave 0.02 every time, from one 648 px block that keeps its box, the hero settling. The backdrop layer is fixed and contained, so it cannot shift layout.
- **Next step.** TASK-0101 logs the shift sources in the perf spec, so the next failure names its cause.

### Peers
- **Apple Weather (iOS).** A full-screen sky animated by condition and time of day: rain, snow, cloud, stars and the sun's position. Content sits in translucent, blurred modules.
- **Google's Pixel Weather.** A full-screen illustrated scene that changes with the condition and the hour.
- **Carrot Weather.** Condition-coloured backgrounds behind opaque modules.
- **Flowx and Windy.** The data is the background, as a graph and a map. Neither is a fit for a page of cards.

The pattern the strong ones share is **a scene, not a tint**: a sky that is plainly the sky, with content in translucent panels over it.

## Decision
Graduated into [ADR-0032](../../adrs/accepted/adr-0032-visible-backdrops.md), which amends ADR-0031 §3, §4 and §6, and into TASK-0101 to TASK-0105 (Group V). All three themes stay, each with its own subject: the sky, the land and the sea.

| Slice | What | Task |
|---|---|---|
| V1 | The colour floor, Live sky as a full-height gradient, taller Tideline waves, and a visibility check on every backdrop | TASK-0101 |
| V2 | Translucent cards behind any backdrop, with opaque fallbacks | TASK-0102 |
| V3 | Seasons as a landscape: hills in the season's colour | TASK-0103 |
| V4 | Tideline from the sea: wave height and wind | TASK-0104 |
| V5 | Live sky at night and in weather: stars, rain and snow | TASK-0105 |

**Not taken:**
- **Weather motion in every theme:** it would crowd Seasons and Tideline.
- **Lightning:** WCAG 2.3.1 (three flashes).
- **Images or a canvas:** the CSP and ADR-0016 stay as they are, and SVG and CSS are enough.
- **Dropping a theme:** each now has a subject of its own.

## Sources
- Apple, [Human Interface Guidelines: Materials](https://developer.apple.com/design/human-interface-guidelines/materials).
- MDN, [`backdrop-filter`](https://developer.mozilla.org/en-US/docs/Web/CSS/backdrop-filter) and [`prefers-reduced-transparency`](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-transparency).
- W3C, [WCAG 2.2 SC 2.3.1 Three Flashes or Below Threshold](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html).
- Björn Ottosson, [A perceptual color space for image processing](https://bottosson.github.io/posts/oklab/) (OKLab, used for the colour differences).
