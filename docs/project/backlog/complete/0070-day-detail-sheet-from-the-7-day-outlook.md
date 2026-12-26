---
id: 'TASK-0070'
title: "Day detail sheet from the 7-day outlook"
status: Complete
prs: ["#66"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - SPIKE-0060
  - TASK-0066
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0070
mutation_scope: []
---

# TASK-0070: Day detail sheet from the 7-day outlook

## Summary
Selecting a day in the 7-day outlook opens a detail sheet: a bottom sheet on a phone, a side panel on desktop, using the existing `useDialog`.
- **Content:** that day's hourly meteogram (reusing TASK-0066's chart over 24 h), the NWS day and night narrative, sunrise and sunset, the tide highs and lows for the day, and the normal and record from `climate.json` where available.
- **Navigation:** swipe or arrow keys move between days, and focus returns to the day row on close.

**Design decisions (refined 2026-12-25):**
- **Layout.** The sheet is a `<dialog>`: a bottom sheet under 600 px (`inset: auto 0 0`, `max-height: 85dvh`, with a drag handle that is a visual cue only) and a right-side panel above that.
- **Content.** The day's meteogram over local midnight to midnight, from `hourly.json` hours where the forecast covers it; days beyond the hourly range show "Hourly detail starts closer to the day". Also the NWS day and night narratives (`daily.json` periods), sunrise and sunset (`almanac.json`), and highs and lows (`tides.json`, which covers 7 days).
- **Navigation.** Previous and next buttons, plus left and right keys while the sheet has focus. Closing returns focus to the day row.

**Touches:** `Outlook.tsx` (each day row becomes a button), new `outlook/DaySheet.tsx` (uses `useDialog` from `AlertDialog.tsx`), `meteogram/Meteogram.tsx` (a `range` prop for a 24 h window), `styles/outlook.css`, tests `Outlook.test.tsx` and `e2e/outlook.spec.ts`.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0070`](../../user_stories/accepted/us-0070-day-detail-sheet-from-the-7-day-outlook.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Open a day
  Given the 7-day outlook
  When the owner selects Saturday
  Then a sheet shows Saturday's hourly chart, narrative, sun times and tides, and Escape returns focus to Saturday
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
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C9.

## Completion Evidence (2026-12-26)

Shipped in #66 (commit `feat(web): open any outlook day in a detail sheet`).

- **Opening.** Each 7-day row is a button that opens a native `<dialog>`: a bottom sheet under 600 px and a right-side panel above that.
- **Contents.** The day's meteogram (local midnight to midnight, or "Hourly detail starts closer to the day"), the NWS day and night narratives, sunrise and sunset, and that day's tides.
- **Navigation.** Previous and next buttons, left and right keys and a swipe move between days. Escape or Close returns focus to the row of the day last shown.
- **Tests.**
  - Vitest: opening, paging and focus return.
  - `e2e/outlook.spec.ts`: a day with chart, narrative, sun times and tides; bottom sheet versus side panel by width; Escape returning focus; a swipe; axe in day and night with the sheet open.

Deviations:
- The meteogram takes the day's hours and a label rather than a `range` prop.
- The climate normal and record are not in the sheet, because `climate.json` covers only today.
