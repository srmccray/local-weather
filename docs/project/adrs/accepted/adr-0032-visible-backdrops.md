# ADR-0032: Visible Backdrops

## Status
Accepted

## Date
2026-12-28

## Context
[SPIKE-0100](../../backlog/complete/0100-spike-evaluate-the-backdrops-and-choose-the-fixes.md) measured the Group T backdrops and found that Live sky changes 0–1 % of the screen and Seasons and Tideline 2–10 %. The causes are colours borrowed from the hero, which stay close to the card for the hero's text, faint radial auras, and opaque cards over most of the screen. ADR-0031 still governs the layer, the choice, the motion rules and the plates. This ADR amends §3, §4 and §6.

## Decision
1. **A backdrop palette with a floor.** `lib/backdropPalette.ts` (pure) derives the backdrop's stops from the sky:
   - Each stop sits at least 0.07 in OKLCH lightness from its theme's page in light (darker), and 0.14 in dark (lighter). Dark is wider because a dark card dilutes what shows through it more; TASK-0102 measured a rainy night at 9 % visible with 0.10.
   - Chroma is raised 1.5×, with a floor of 0.03 and a cap of 0.12, so overcast still reads as a grey-blue sky.
   - The hero keeps its own stops.
2. **Live sky (amends §4).** A full-height vertical gradient: the top stop at the top, the bottom stop at 60 %, easing to a 60/40 mix of the bottom stop and the page at the foot. The auras stay as soft highlights.
3. **Translucent cards (amends §3).**
   - **When.** With any backdrop but Minimal, cards other than the hero are 84 % `--surface-card` (76 % in dark) with `backdrop-filter: blur(12px)`.
   - **Opaque fallbacks.** Cards stay opaque without `backdrop-filter` support, under `prefers-reduced-transparency: reduce` and under `forced-colors: active`.
   - **Plates.** Text outside cards keeps its plates.
4. **Seasons (amends §5).** The sky gradient leaned toward the season, plus two still hill silhouettes in the season's colour along the bottom third.
5. **Tideline (amends §6).**
   - Waves in the bottom 40 vh, at opacities of 0.4–0.6, travelling 12 vh between the day's low and high.
   - Amplitude follows the marine wave height, and drift speed follows the wind.
6. **Live sky detail.**
   - **Stars** at night when the cloud cover is under 50 %, twinkling by opacity.
   - **Rain or snow** while it is falling: a sparse layer that drifts by transform.
   - Both obey ADR-0031 §7 (no motion under reduced motion; paused while hidden).
   - No lightning (WCAG 2.3.1).
7. **Visible, and tested as visible.** An e2e check compares each backdrop's screenshot with Minimal's. At least 10 % of the screen must differ by more than one just-noticeable difference (0.02 in OKLab), in both themes, on a phone and a desktop. The desktop is measured on the first screen; the phone one screen down, because the hero (which keeps its own sky) fills most of a phone's first screen.

## Consequences
- The backdrops look like the sky, the land and the sea, not a tint.
- Contrast now depends on what shows through the cards. The blur and the 84 % mix keep body text at 12:1 or better at the 5th percentile, and axe runs with every backdrop.
- `backdrop-filter` costs compositing on scroll. The lab budget runs with a backdrop as well as with Minimal.
