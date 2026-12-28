---
id: 'TASK-0095'
title: "Keep chart labels legible at every width"
status: Complete
prs: ["#90"]
created: 2026-12-28
target_bc: web
target_release: M14
slice_type: fix
persona: "Quinn"
expected_lines: 180
dependencies: []
governing_adrs:
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0015
governing_stories:
  - US-0095
mutation_scope: []
---

# TASK-0095: Keep chart labels legible at every width

## Summary
**F1 (high).** Both charts draw 10-unit labels in a 720-unit `viewBox`, so a 330 px card renders them about 4.6 px tall: the tide times, the king-tide label and the meteogram axes. Keep the labels a fixed CSS size whatever the chart's width: measure the drawn width (`ResizeObserver`) and set the label `font-size` in viewBox units to `12 px × W / width`, or move the labels into an HTML overlay. Thin the tide-extreme labels when they would collide.

Touches: `web/src/coast/TideCard.tsx`, `web/src/meteogram/`.

**Docs:** the web-frontend row for each touched card.

## Problem Statement & Context
Found by the UX review ([SPIKE-0094](../complete/0094-spike-review-the-dashboard-against-peer-apps.md), [the review](../../../explanation/ux-review-2027.md)).

## Definition of Done (Blackbox Frontdoor TDD)
Vitest: the scale helper (font size for a width, collision thinning). Playwright: at 412 and 1280 px, every `svg text` in the tide and meteogram charts has a bounding height of at least 11 px; axe in both themes.
- Both full e2e runs pass (local and `TZ=UTC`), the lab budget unchanged.

## Acceptance Criteria

```gherkin
Scenario: Chart labels stay readable
  Given the dashboard at 412 px and at 1280 px wide
  When Quinn reads the tide chart and the 48-hour chart
  Then every text label in both charts renders at least 11 CSS px tall
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 180 lines.
- No new dependencies (ADR-0016). The Tideline identity stands (ADR-0027).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence (2026-12-28)

Shipped in #90 (`fix(web): keep chart labels legible at every width`). Deployed by the main-branch pipeline on 2026-12-28.

- **Measured.** At 412 and 1280 px every chart label is at least 11 px tall, against 4.6–5 px before, and none sits outside its chart.
- **Tests.** Vitest for placement and thinning.
