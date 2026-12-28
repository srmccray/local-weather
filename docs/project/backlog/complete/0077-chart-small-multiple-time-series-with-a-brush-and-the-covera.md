---
id: 'TASK-0077'
title: "Chart small-multiple time series with a brush, and the coverage matrix"
status: Complete
prs: ["#78"]
created: 2026-12-27
target_bc: web
target_release: M10
slice_type: feat
persona: "Wren"
expected_lines: 420
dependencies:
  - TASK-0076
governing_adrs:
  - ADR-0028
  - ADR-0016
  - ADR-0027
governing_prds:
  - PRD-0016
governing_stories:
  - US-0077
mutation_scope: []
---

# TASK-0077: Chart small-multiple time series with a brush, and the coverage matrix

## Summary
The two primary views:

- **Time series.** `explore/SeriesView.tsx`:
  - **Overview.** A 40 px overview strip of the whole range, with a brush (`explore/brush.ts`): pointer drag, plus the keys Left/Right (move 10%), Shift+Left/Right (resize) and Home/End.
  - **Panels.** One 120 px panel per variable for the brushed window, with up to 4 stations per panel. Each station is drawn as a min/max band (`fill-opacity`) with its mean line, and told apart by colour, dash pattern and a direct end label.
  - **Readout.** The hover/focus readout shows the time, each station's mean, and its min to max.
  - **Data.** The brush refetches `series` with `buckets` set to the panel's pixel width, capped at 1,000.
  - **Table.** "Show as table" renders the visible buckets as a `<table>` (time, then per station min/mean/max).
  - **Charting.** Scales come from the existing `lib/chart.ts` (`linearScale`, `niceDomain`). The new `explore/timeScale.ts` provides time ticks.
- **Coverage.** `explore/CoverageView.tsx`:
  - provider rows by hour columns from `/api/v1/coverage`
  - cells coloured with the `--signal-*` tokens and marked with a glyph (✕ failed, ◐ late, · missed)
  - a legend, and a table equivalent listing only the non-succeeded hours
  - Arrow keys move a roving focus across cells and announce provider, hour and status.

**Docs:** `data-explorer.md` (views, keys).

## Problem Statement & Context
Wren cannot compare stations or see which providers delivered on which runs (PRD-0016, checkable outcomes 1 and 2).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: `brush.ts` key handling, the clamping of a window inside a range, and the `timeScale` tick tables.
- Playwright with fixture API responses (routes stubbed at `/api/v1/*`, as for `auth/me`): a chart in 3 interactions or fewer, the brush works from the keyboard, the table matches, axe passes in both themes, and forced colours keep the glyphs.
- Files stay under 400 lines each. The views are split into a panel, an overview and a legend as needed.

## Acceptance Criteria

```gherkin
Scenario: Three interactions to a chart
  Given the explorer
  When Wren picks "Wind gust", ticks KNUW and picks "30 d"
  Then a gust panel for KPAE and KNUW over 30 days is drawn, with a table equivalent
```

```gherkin
Scenario: A provider failing for 3 runs shows as 3 marked cells
  Given a fixture run ledger where nws-observations failed for 3 consecutive runs
  When Wren opens the coverage view for that day
  Then the nws-observations row shows 3 cells marked failed, by colour and by glyph
  And the coverage table lists the same 3 hours as failed
```

## Mutation Testing Scope
- Web only. The pure helpers are covered by exhaustive Vitest tables, as for `verification/rank.ts` (TASK-0059).

## Hypothesis Invariant Properties
- In Vitest, the brush window always stays inside the range, has a width of at least one bucket, and moving it and moving it back restores it.

## Scope & Architectural Invariants
- Target Bounded Context: `web`. Pure logic lives in `analytics` or `web/src/explore`; routes live in `composition` (ADR-0007).
- Estimated Implementation Diff: about 420 lines.
- No new dependencies. Charts are hand-made SVG (ADR-0016).
- No precise home position in any response, log or fixture (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- SPIKE-0074 (small multiples over horizon charts; overview and detail; nullity matrix).

## Completion Evidence (2026-12-28)

Shipped in #78 (`feat(web): chart small-multiple series with a brush, and the coverage grid`).

- **Tests.** Vitest for the brush, scale and coverage grid. Playwright for the series and coverage views, with a 3-failure fixture and axe in both themes.
