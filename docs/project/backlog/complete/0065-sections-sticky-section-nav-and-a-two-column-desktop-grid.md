---
id: 'TASK-0065'
title: "Sections, sticky section nav and a two-column desktop grid"
status: Complete
prs: ["#64"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - SPIKE-0060
  - TASK-0061
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0065
mutation_scope: []
---

# TASK-0065: Sections, sticky section nav and a two-column desktop grid

## Summary
- **Sections.** The cards are grouped under four named sections: **Now** (alerts, hero, 48 hours, 7 days), **Coast** (tides, marine, radar), **Sky** (sun and moon) and **Climate** (normals, water year, the last year). Each is a `<section>` with a heading.
- **Section nav.** A sticky row of chips under the header, which scroll-spies with IntersectionObserver.
  - Progress shows as a hairline, via a scroll-driven animation where supported and a static active state otherwise.
  - Selecting a chip scrolls to its section and moves focus there.
- **Compact header.** Once the hero has scrolled away, the header shows the current temperature and condition as a pill.
- **Desktop.** From 900 px wide, sections lay out in a two-column grid, with wide cards (48 hours, radar, the last year) spanning both columns. Cards size themselves with container queries, not viewport breakpoints.

**Design decisions (refined 2026-12-25):**
- **Sections.** Each `<section aria-labelledby>` has an `h2` (visually hidden for Now); card titles become `h3`.
- **Scroll spy.** IntersectionObserver with `rootMargin` set to the sticky header and nav heights. Each chip is an `<a href="#coast">` with `aria-current="true"` on the current one; selecting a chip scrolls smoothly, or instantly under reduced motion, then focuses the section heading (`tabIndex=-1`).
- **Progress hairline.** `animation-timeline: scroll(root)` under `@supports`.
- **Header temperature.** It observes the hero and shows `47° Light rain` in the header once the hero is out of view.
- **Grid.** The sections are `container-type: inline-size`. At `@container (min-width: 56rem)` a section's cards flow in `grid-template-columns: repeat(2, minmax(0, 1fr))`, and the 48 hours, radar and last-year cards use `grid-column: 1 / -1`.

**Touches:** `App.tsx` (sections), new `layout/SectionNav.tsx` and `layout/useScrollSpy.ts`, new `layout/HeaderTemp.tsx`, `styles/dashboard.css`, new `styles/layout.css`, `e2e/layout.spec.ts` (new), and every card's root (no change beyond its section).

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0065`](../../user_stories/accepted/us-0065-sections-sticky-section-nav-and-a-two-column-deskt.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Jump to a section
  Given the dashboard on a phone
  When the owner selects the Coast chip
  Then the Tides card is at the top, the Coast chip is current, and focus is on the Coast heading
```

```gherkin
Scenario: Desktop uses the width
  Given a 1440 px viewport
  When the dashboard renders
  Then Now and Coast cards sit in two columns and the page is under 60% of the single-column height
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 300 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C4.

## Completion Evidence (2026-12-26)

Shipped in #64 (commit `feat(web): group cards into sections with a sticky nav and a desktop grid`). The deploy succeeded at aa48e1c, and unsigned requests still answer `302` for `/` and `/sw.js` and `401` for `/data/now.json`.

- **Sections.** The dashboard is four `<section>`s: Now, Coast, Sky and Climate. Card titles are `h3`, while dialogs keep `h2`.
- **Nav.** A sticky chip nav sits under the header.
- **e2e.** `e2e/layout.spec.ts` covers the following:
  - Selecting Coast puts Tides just under the nav, marks Coast `aria-current`, focuses the Coast heading and sets `#coast`. axe passes.
  - The current chip follows the scroll, and the last section is current at the page's end.
  - Once the hero scrolls away, the header repeats `47°F Light Rain`, and the header stays at most 64 px tall.
  - At 1440 px, Tides and Marine share a row, the hero sits beside the 48 hours, and the page is under 60% of its 412 px height. axe passes.
- **Vitest.** `layout/sections.test.ts` covers the spy's choice.

Three deviations:
- From 72rem the grid uses three phone-width columns, not two, to meet the 60% density target. DOM order still matches visual order.
- The header pill is positioned out of flow, so the header's height does not depend on font metrics. CI's Linux fonts had wrapped the subtitle.
- The outlook and history loading states carry their layout classes, so cards do not jump columns when data arrives.
