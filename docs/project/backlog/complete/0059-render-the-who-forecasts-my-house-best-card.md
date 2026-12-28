---
id: 'TASK-0059'
title: "Render the \"Who forecasts my house best?\" card"
status: Complete
prs: ["#75"]
created: 2026-12-25
target_bc: web
target_release: M8
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0058
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0008
governing_stories:
  - US-0059
mutation_scope: []
---

# TASK-0059: Render the "Who forecasts my house best?" card

## Summary
A dashboard card from `verification.json`:

- **Headline:** "Best at 24 h: ECMWF, off by 1.1°F on average (runs 0.4°F warm)", converted to the owner's units. When nothing is ranked yet, it says "Scoring needs more data: 12 of about 90 days so far".
- **Temperature table:** sources as rows and 24, 48 and 72 h as columns, showing MAE with a small bias arrow (warm or cool). Pending cells show "—" with "n = 10" as text.
- **Rain:** a skill bar per source at 24 h, centred on "no better than the usual chance".
- **Footnote:** the stations it was scored against, the window, and "a model, not a guarantee".
- **Accessibility:** a real `<table>` with header scopes, ranks given in text as well as colour, and axe in both themes.
- **Pure helpers** (`src/verification/rank.ts`): `best(rows, lead)`, `biasText(c, units)` and `pendingText(days)`, with Vitest tables.

**Docs:** `web-frontend.md` (component row), the how-to "Use the dashboard" ("Who forecasts best?").

## Problem Statement & Context
Forecast versions have been stored since TASK-0012 and TASK-0049 (NWS, and Open-Meteo `best_match`, `gfs_hrrr`, `ecmwf_ifs025` and `gem_hrdps_continental`). Vintages older than 30 days are pruned to the verification leads {6, 12, 24, 48, 72, 120, 168} h (TASK-0034). Our own hourly observations arrive every hour. Nothing scores the forecasts yet (PRD-0008).

- Governing PRD: [`PRD-0008: Forecast Verification`](../../product/accepted/prd-0008-forecast-verification.md)
- Governing story: [`US-0059`](../../user_stories/accepted/us-0059-render-the-who-forecasts-my-house-best-card.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: The card names the best source
  Given a verification.json with ranked temperature rows
  When the dashboard renders
  Then the headline names the lowest MAE at 24 h with its bias in the owner's units
```

```gherkin
Scenario: Not enough data yet
  Given a verification.json with only pending rows from 12 days
  When the dashboard renders
  Then the card says scoring needs more data and shows 12 of about 90 days
```

## Mutation Testing Scope
- Web only. `verification/rank.ts` is covered by exhaustive Vitest tables (ties, all pending, missing leads), as for `units` and `freshness` (TASK-0017).

## Hypothesis Invariant Properties
- In Vitest, `best` never returns a pending row and is stable under row order.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 300 lines.
- No new dependencies. Charts are hand-made SVG (ADR-0016).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- PRD-0008's candidate slice names the card "Who forecasts my house best?". Its checkable outcome (MAE and bias at 24, 48 and 72 h after 90 days) is checkable from about 2027-03-25.

## Completion Evidence (2026-12-27)

Shipped in #75 (`feat(web): add the "Who forecasts my house best?" card`).

- **Prod** (headless, owner session in memory, 2026-12-28): the card reads "Scoring needs more data: 2 of about 90 days so far", with 0 CSP violations.
- **Tests.**
  - Vitest tables for `verification/rank.ts` (ties, all pending, missing leads, order stability) and for the card.
  - Playwright: the headline in US units, the table, the rain bars, the pending state, and axe in both themes.
- **CI fix.** The card overflowed the 320 px / 200% reflow check by 6 px in CI fonts. The rain rows now wrap, and the table scrolls inside a focusable region.
