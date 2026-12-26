---
id: 'TASK-0073'
title: "Front-end performance budget in CI"
status: Complete
prs: ["#61"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 160
dependencies:
  - SPIKE-0060
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0073
mutation_scope: []
---

# TASK-0073: Front-end performance budget in CI

## Summary
Keep the identity work fast on a phone:
- **Bundle budget.** A build-size check in CI: gzipped JS ≤ the 2026-12-25 baseline + 25 kB and CSS ≤ baseline + 10 kB, recorded in `web/budget.json`.
- **Lab check.** A Playwright test on the preview build, with a throttled CPU (4×) and slow 4G, asserting LCP < 2.0 s, CLS < 0.05 and no long task over 200 ms after load, using `PerformanceObserver`.
- **Motion performance.** Animations touch only `transform` and `opacity`. A lint rule rejects animated layout properties in `styles/motion.css`.

**Design decisions (refined 2026-12-25):**
- **Baseline.** Measured on the TASK-0062 commit's parent and written to `budget.json`, with the allowance (+25 kB JS, +10 kB CSS) applied in the test, not the file.
- **Perf test.** It runs in Chromium only, because CDP is required. It skips if CDP is unavailable rather than failing silently, and logs the measured values.
- No CI workflow change: the `pwa` project already builds and runs in CI (TASK-0020).

**Touches:** new `web/budget.json` (the baseline from the 2026-12-25 build: gzipped JS and CSS bytes), new `e2e/budget.spec.ts` in the `pwa` project (reads `dist/assets`, gzips with `node:zlib`, compares), new `e2e/perf.spec.ts` (pwa project: CDP CPU throttling 4×, network slow 4G emulation, LCP and CLS via `PerformanceObserver` in `addInitScript`), `styles/motion.css` lint as a Vitest test (no `width`, `height`, `top`, `left`, `margin` or `padding` inside `@keyframes`).

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0073`](../../user_stories/accepted/us-0073-front-end-performance-budget-in-ci.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: The budget holds
  Given the production build
  When the budget check runs
  Then JS and CSS are within budget and the lab LCP is under 2.0 s on throttled mobile
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 160 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C12.

## Completion Evidence (2026-12-25)

Shipped in #61 (commits `test(web): add a front-end performance budget and motion lint` and `fix(web): hold the first paint until the banner and hero models settle`).

- **Budget.** `web/budget.json` records 69,878 B of gzipped JS (including `sw.js`) and 4,459 B of CSS, with +25 kB and +10 kB allowed in `e2e/budget.spec.ts`. The sizes are measured in the browser with `CompressionStream`, because the web project has no Node types.
- **Lab.** `e2e/perf.spec.ts` runs at 4x CPU and slow 4G through CDP. Three full runs measured LCP of about 1.05 s, CLS 0.007, and no long task over 200 ms after load.
- **Motion lint.** `src/styles/motion-lint.test.ts` checks every stylesheet's `@keyframes` and `transition` lists. Vitest now loads `?raw` CSS (`test.css.include`), and the lint fails on empty text, so it cannot pass vacuously.

The lab test found a real, intermittent CLS of up to 0.92: a late `alerts.json` pushed the page down. `useFirstPaint` now holds the cards behind the skeleton until `now.json`, `alerts.json` and `hourly.json` settle, for at most 1.5 s.
