# ADR-0027: Tideline Visual Identity and Motion System

## Status
Accepted

## Date
2026-12-25

## Context
PRD-0011 gives the dashboard its own identity, tied to Greenbank's water, sky and trees, and a motion language for it. [SPIKE-0060](../../backlog/complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md) found that:

- the shipped look was a generic blue-accent dashboard, with almost no motion
- movie-ranking-v2's engineering patterns transfer, but its cinema palette and ambient glows do not

ADR-0016 already forbids new UI dependencies and requires semantic tokens. This ADR fixes the token roles, the motion tiers and the reduced-motion policy that every PRD-0011 slice uses.

## Decision
1. **Colour roles.** `web/src/styles/tokens.css` defines five roles in OKLCH:
   - **sky:** the `--sky-*` hero stops (dawn, day, dusk, night, overcast)
   - **water:** `--water-1` to `--water-4` and `--water-line`
   - **evergreen:** the accent `--evergreen-1` and `--evergreen-focus`
   - **driftwood:** surfaces and lines, `--driftwood-*`
   - **signal:** alerts by severity, plus service state, `--signal-*`

   The older semantic names (`--surface-*`, `--text-*`, `--accent`, `--status-*`) remain as aliases, so components keep using them.
2. **Themes.** Every colour token is one `light-dark()` pair. The theme blocks only set `color-scheme`:
   - `light` on `:root`
   - `dark` under `[data-theme=night]`, or under `prefers-color-scheme: dark` unless `[data-theme=day]` is set

   This keeps one source per colour and leaves TASK-0022's System/Day/Night switching unchanged.
3. **Contrast is tested.** `styles/tokens.test.ts` reads `tokens.css`, resolves `var()` and `light-dark()`, converts OKLCH with `lib/color.ts`, and checks the declared pairs in both themes:
   - 4.5:1 for text, accent and signal text on surfaces
   - 3:1 for water graphics and the focus ring

   A new text-on-surface use must add its pair.
4. **Type.** The system font stack, with no web fonts. Numerals are tabular by default, set on `body`. The scale is `--type-display`, `--type-title`, `--type-body` and `--type-caption`.
5. **Motion tiers.** "Weather moves slowly":
   - `--motion-quick` (140 ms) for controls and menus
   - `--motion-settle` (360 ms) for content arriving and values changing
   - `--motion-drift` (900 ms) for ambient sky changes

   There is one ease, `--ease-weather: cubic-bezier(0.2, 0.7, 0.2, 1)`. Motion touches only `transform`, `opacity` and discrete properties. TASK-0073's lint enforces this in every stylesheet, and its budget test bounds the cost.
6. **Reduced motion.** `styles/motion.css` sets the tiers to 0 ms and turns off every animation and transition under `prefers-reduced-motion: reduce`. The one exception is an element marked `data-motion="essential"`. Script-driven motion asks `lib/motion.ts` (`useReducedMotion`, `prefersReducedMotion`) and renders the end state.
7. **Motif.** `<Tideline/>` draws the next 24 h of tide as a 2 px `--water-line` hairline on the header's bottom edge. It is decorative (`aria-hidden`), and the data stays in the Tides card.

## Consequences
- A new colour is a role token with both themes in one place, and it is contrast-tested when it carries text.
- `light-dark()` needs Chrome 123, Safari 17.5 or Firefox 120 (Baseline 2024). Older browsers get invalid colours. That is acceptable for a single-owner site on current devices.
- Components must never hard-code durations or easings. A component that animates must still read correctly with motion off.
- Reversal is cheap. The aliases mean a palette change touches only `tokens.css` and its test.
