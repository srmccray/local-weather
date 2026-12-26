---
id: 'TASK-0068'
title: "Apply the motion system: reveals, chart draw-on, number tweens and view transitions"
status: Complete
prs: ["#64"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 320
dependencies:
  - SPIKE-0060
  - TASK-0062
  - TASK-0065
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0068
mutation_scope: []
---

# TASK-0068: Apply the motion system: reveals, chart draw-on, number tweens and view transitions

## Summary
Motion that explains change, once, and never loops for decoration:
- **Card reveals.** Sections fade and rise 8 px as they first enter the viewport, staggered 40 ms within a section. This uses a scroll-driven `view()` timeline where supported, and IntersectionObserver otherwise.
- **Chart draw-on.** Lines draw with `stroke-dashoffset` over `--motion-settle`, and bars grow from the baseline, on first view only.
- **Number tweens.** When a refreshed read model changes the temperature or a value, it counts to the new value over 360 ms (`requestAnimationFrame`). Screen readers get only the final value.
- **View transitions.** Theme and unit switches cross-fade with `document.startViewTransition` where supported. The sheet and drawer use the exit-presence hook.
- **Reduced motion.** All of it is off under reduce, verified by `getAnimations()`. axe runs after animations settle, as movie-ranking-v2 does.

**Design decisions (refined 2026-12-25):**
- **Reveal.** `useReveal(ref)` sets `data-revealed` once on first intersection. CSS animates opacity from 0 and translateY from 8 px over `--motion-settle`, staggered by `--i * 40ms`. Where `animation-timeline: view()` is supported, a scroll-driven variant is used instead.
- **Tween.** `useTween(value, 360)` uses `requestAnimationFrame` with ease-out. The visible text tweens, and a visually hidden span holds the final value for assistive technology. It returns the final value immediately under reduced motion.
- **View transitions.** `withViewTransition(fn)` calls `document.startViewTransition(fn)` when available and motion is allowed, else `fn()`. `::view-transition-old(root)` and `new(root)` cross-fade over `--motion-quick`.
- **e2e.** One test checks that after load and a refresh nothing animates except the changed hero value. Another, under `reducedMotion: 'reduce'`, asserts `document.getAnimations().length === 0` after 1 s, with the radar paused.

**Touches:** new `lib/useReveal.ts`, `lib/useTween.ts`, `lib/viewTransition.ts`; `styles/motion.css` (reveal, draw-on and grow classes); `ThemeContext.tsx` and `UnitsContext.tsx` (setters wrapped in `withViewTransition`); `Hero.tsx` (tweened temperature); the chart components (`data-draw` on lines and bars); `AlertDialog.tsx` and the profile menu (`useExitPresence`); `e2e/motion.spec.ts` (new); `e2e/models.ts` (`settled(page)` before axe).

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0068`](../../user_stories/accepted/us-0068-apply-the-motion-system-reveals-chart-draw-on-numb.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: A refresh animates only what changed
  Given the dashboard is showing 47°F
  When now.json refreshes to 49°F
  Then the hero counts to 49°F and other cards do not re-animate
```

```gherkin
Scenario: Reduced motion turns it all off
  Given prefers-reduced-motion is reduce
  When the dashboard loads and the theme is switched
  Then no animations run and the switch is instant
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
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C7.

## Completion Evidence (2026-12-26)

Shipped in #64 (commit `feat(web): add scroll reveals, count-up refreshes and cross-faded switches`).

- **Reveals.** Cards below the fold rise and fade in once, staggered 40 ms within a row, and the 48-hour temperature line and the tide curve draw on. Cards on screen at load are `data-reveal="none"` and never animate. Lab results are unchanged: LCP about 1.05 s, CLS 0.019, no long task over 200 ms.
- **Refreshes.** On a refresh, the hero temperature counts from 47°F through 48°F to 49°F, while its accessible name is only `Temperature 49°F`. No reveal or draw-on runs on refresh (`e2e/motion.spec.ts`).
- **Switches.** Theme and unit switches cross-fade with View Transitions where supported.
- **Dialogs.** They ease in and out with `@starting-style` and `allow-discrete`.
- **Reduced motion.** `document.getAnimations()` is empty a second after load and after switching to Night, and no card carries `data-reveal`.
- **axe.** It now runs after `e2e/settle.ts` reveals every card and waits for finite animations, so below-the-fold cards are checked on their final colours.

Deviations:
- No `useExitPresence` hook: dialogs and the profile menu exit with CSS discrete transitions, so no JS is needed.
- Bars do not grow on reveal; only lines draw on, which keeps the motion lint's transform-and-opacity rule simple.

Verification: Vitest 482 passed, Playwright 99 passed. Budget: JS 74.5 kB and CSS 6.2 kB gzip.
