---
id: 'TASK-0072'
title: "Accessibility pass: forced colours, 200% zoom and chart data tables"
status: Complete
prs: ["#67"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Quinn"
expected_lines: 260
dependencies:
  - SPIKE-0060
  - TASK-0065
  - TASK-0066
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0072
mutation_scope: []
---

# TASK-0072: Accessibility pass: forced colours, 200% zoom and chart data tables

## Summary
- **Forced colours.** `@media (forced-colors: active)` maps every token to system colours. Charts keep their lines visible with `CanvasText`, and heatmap cells keep labelled patterns.
- **Text scaling.** At 200% text zoom (and 320 CSS px reflow), no content is clipped and no horizontal scroll appears except in the radar and the calendar, which scroll by design. This is checked by a Playwright test at `zoom: 2`.
- **Charts.** Each chart (the 48 hours, tides, the month and the water year) gets a "Show as table" disclosure with the same data, so every chart has a non-visual equivalent.
- **Focus.** A visible focus ring token, checked at 3:1 against every surface.

**Design decisions (refined 2026-12-25):**
- **Forced colours.** Under `@media (forced-colors: active)`: chart strokes use `CanvasText`, accents `Highlight`, bars and cells get `forced-color-adjust: none` only where patterns carry meaning (the heatmap bins add `data-bin` patterns via `background-image` stripes).
- **Zoom and reflow.** Playwright runs `page.emulateMedia({ forcedColors: 'active' })` with axe. A 320 × 640 viewport at `zoom: 2` (via `document.documentElement.style.zoom`) checks that each card's `scrollWidth` is at most its `clientWidth`, except the radar and the heatmap scroller.
- **Focus ring.** `--focus-ring: 3px solid var(--evergreen-focus)` with a 2 px offset on every interactive element, checked at 3:1 against all surfaces in the token test.

**Touches:** new `styles/a11y.css` (`forced-colors` overrides, a focus ring token), every chart component (a `<details>` "Show as table": the 48 hours via TASK-0066, `TideCard`, `ClimateCard` month chart, `WaterYearCard` and `HistoryHeatmap` already has a grid), `e2e/a11y.spec.ts` (new).

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0072`](../../user_stories/accepted/us-0072-accessibility-pass-forced-colours-200-zoom-and-cha.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Forced colours keep charts readable
  Given forced-colors is active
  When the dashboard renders
  Then chart lines and axes use system colours and axe passes
```

```gherkin
Scenario: Reflow at 320 px
  Given a 320 px wide viewport at 200% text
  When the dashboard renders
  Then no card scrolls horizontally except the radar and the last-year calendar
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 260 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C11.

## Completion Evidence (2026-12-26)

Shipped in #67 (commit `feat(web): keep charts readable in forced colours, reflow and as tables`).

- **Forced colours.** `styles/a11y.css` uses `CanvasText` for lines, axes and markers, `Highlight` for bars, and transparent shading. The heatmap carries its bins as patterns.
  - `e2e/a11y.spec.ts` checks the following under `forcedColors: 'active'`, and axe passes:
    - The 48-hour temperature line, the tide line and the axes resolve to the text colour.
    - Night shading is transparent.
    - Heatmap bins keep their patterns.
- **Reflow.** A 640 px window at `zoom: 2` lays out at 320 CSS px and 200%. No card scrolls sideways except the radar and the calendar, and the page does not either.
- **Tables.** Every chart (the 48 hours, tides, the month and the water year) has a "Show as table" disclosure through `charts/ChartTable.tsx`. The e2e opens each, and axe passes.
- **Focus.** Rings use `--focus-ring`, tested at 3:1 against every surface.

Deviation: the reflow check uses a 640 px window at zoom 2 rather than a 320 px window at zoom 2. The latter would lay out at 160 CSS px, which is below what WCAG 1.4.10 asks.

Verification: Vitest 590 passed, Playwright 129 passed in both the local time zone and UTC.
