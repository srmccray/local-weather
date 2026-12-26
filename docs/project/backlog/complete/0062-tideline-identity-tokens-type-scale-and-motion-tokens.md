---
id: 'TASK-0062'
title: "Tideline identity tokens, type scale and motion tokens"
status: Complete
prs: ["#61"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Quinn"
expected_lines: 320
dependencies:
  - SPIKE-0060
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0062
mutation_scope: []
---

# TASK-0062: Tideline identity tokens, type scale and motion tokens

## Summary
The design foundation every later slice consumes, recorded in ADR-0027 ("Tideline visual identity and motion system").
- **Tokens.** `tokens.css` moves to OKLCH, using `light-dark()` where the theme only flips lightness, and keeps today's semantic names working.
  - New roles: `--sky-*` (the dawn, day, dusk and night stops), `--water-*`, `--evergreen-*` (the accent and focus), `--driftwood-*` (surfaces) and `--signal-*`.
  - `--viz-*` is kept.
  - Every text and surface pair is checked by a contrast test that reads the token file, at AA in both themes.
- **Type scale.** Tokens for the display, title, body and caption sizes, with `font-variant-numeric: tabular-nums` as the default for data.
- **Motion tokens and policy (`styles/motion.css`):**
  - tiers `--motion-quick` (140 ms), `--motion-settle` (360 ms) and `--motion-drift` (900 ms)
  - one ease, `--ease-weather: cubic-bezier(0.2, 0.7, 0.2, 1)`
  - a global reduced-motion rule
  - a `useReducedMotion()` hook for script-driven motion
- **Tideline motif.** A reusable `<Tideline/>` hairline drawing today's tide curve under the header, from `tides.json`. It is decorative and `aria-hidden`, with the data still in the Tides card.

**Design decisions (refined 2026-12-25):**
- **Tokens.** They stay as plain custom properties per theme block (`:root`, `[data-theme=night]` and the `prefers-color-scheme` fallback), so the existing System/Day/Night switching is untouched. `light-dark()` is used only inside the new role tokens.
- **Contrast test.** It parses `tokens.css` for each theme block and checks a declared list of pairs: text on page, on surface and on raised surface; accent on surface; signal on surface. Body text needs 4.5:1, and large text and graphics 3:1.
- **Reduced motion.** `motion.css` holds a single `@media (prefers-reduced-motion: reduce)` rule setting `animation: none; transition: none` on everything except elements marked `[data-motion=essential]` (the radar loop). This replaces the radar's own rule.
- **`<Tideline/>`.** It renders under the header from `tides.json` extremes using the TASK-0021 `tideCurve` helpers, with a 2 px stroke in `--water-line`, `aria-hidden`. It is hidden when `tides.json` is missing.

**Touches:** `styles/tokens.css` (rewritten in OKLCH; all existing names kept as aliases), new `styles/motion.css`, new `lib/color.ts` (OKLCH to sRGB and the WCAG contrast ratio, pure), new `lib/motion.ts` (`useReducedMotion`), new `Tideline.tsx` and `styles/tideline.css`, new `tokens.test.ts`, `docs/project/adrs/accepted/adr-0027-tideline-visual-identity-and-motion-system.md` and the ADR registry, `web-frontend.md`.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0062`](../../user_stories/accepted/us-0062-tideline-identity-tokens-type-scale-and-motion-tok.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Every token pair meets AA
  Given the day and night token sets
  When the contrast test runs
  Then every declared text and surface pair is at least 4.5:1 and every large or graphic pair at least 3:1
```

```gherkin
Scenario: Reduced motion is global
  Given prefers-reduced-motion is reduce
  When the dashboard loads
  Then document.getAnimations() is empty after 1 second
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 320 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C1.
- ADR-0027 is drafted in this slice.

## Completion Evidence (2026-12-25)

Shipped in #61 (commit `feat(web): add the Tideline identity tokens, motion policy and ADR-0027`), with ADR-0027 accepted.

- **Contrast.** `styles/tokens.test.ts` resolves `var()` and `light-dark()` from `tokens.css` itself. It checks 27 pairs in each theme: text, accent and signal text at 4.5:1, and water graphics and the focus ring at 3:1. All pass. `lib/color.ts` matches reference OKLCH to sRGB conversions (for example, `oklch(62.8% 0.2577 29.23)` is #ff0000).
- **Reduced motion.** Under `reducedMotion: 'reduce'`, `document.getAnimations()` is empty a second after opening the menu (`e2e/identity.spec.ts`).
- **Tideline.** It renders under the header and is `aria-hidden`.
- **axe** passes with the menu open in both themes.

Two additions:
- `fetchReadModel` now shares concurrent reads of one model, so the tideline costs no extra request.
- The profile panel stays hidden until it opens, fixing a one-frame flash that axe caught.

Deviation: `light-dark()` is used for every colour token rather than only the new roles, so the night palette is no longer duplicated in two blocks.
