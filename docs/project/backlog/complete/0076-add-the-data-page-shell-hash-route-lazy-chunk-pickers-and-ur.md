---
id: 'TASK-0076'
title: "Add the Data page shell: hash route, lazy chunk, pickers and URL state"
status: Complete
prs: ["#78"]
created: 2026-12-27
target_bc: web
target_release: M10
slice_type: feat
persona: "Wren"
expected_lines: 320
dependencies:
  - TASK-0075
governing_adrs:
  - ADR-0028
  - ADR-0016
  - ADR-0027
governing_prds:
  - PRD-0016
governing_stories:
  - US-0076
mutation_scope: []
---

# TASK-0076: Add the Data page shell: hash route, lazy chunk, pickers and URL state

## Summary
The explorer's frame, with no charts yet:

- **Route.** `src/explore/route.ts`:
  - `parseView(hash)` and `formatView(view)` hold the variable, stations, `from`, `to`, the brush window and the active view.
  - `useHashView()` keeps them in step with `location.hash` (`hashchange`), with no router dependency (ADR-0016).
- **Entry.** `App.tsx` renders `<Explorer>` via `React.lazy(() => import("./explore/Explorer"))` when the hash starts with `#/explore`, and the dashboard otherwise.
  - The profile menu gains a "Data" item.
  - The explorer header has "← Dashboard".
- **Pickers.**
  - Variable: a `<select>` grouped as Observations and Daily history.
  - Stations: checkboxes, at most 4, from `/api/v1/stations`.
  - Range: presets (24 h, 7 d, 30 d, 1 y, All), plus two `<input type="date">`.
  - The pickers drive an empty panel area that later slices fill.
- **Budget.** `e2e/budget.spec.ts` asserts that no explorer module is in the entry: the entry JS contains no `explore/` source path marker, and its size is within 1 kB of the main build's.
- **Fetching.** `src/explore/api.ts`, typed from the generated OpenAPI types, with an `AbortController` per view change.

**Docs:** `web-frontend.md` (route and lazy chunk), and the how-to "Use the dashboard" gains an "Explore the data" section.

## Problem Statement & Context
PRD-0016 asks for a Data page behind the same sign-in that leaves the dashboard as fast as it is. `/data/*` is already the read-model path, so the page needs a route that needs no edge change.

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest tables for `parseView` and `formatView` (round trip, unknown keys, bad dates, more than 4 stations clamped).
- Playwright: open from the profile menu, the URL holds the view, Back returns to the dashboard, and axe passes in both themes.
- The budget spec's entry assertion passes.

## Acceptance Criteria

```gherkin
Scenario: The Data page loads on demand
  Given the signed-in dashboard
  When Wren chooses "Data" in the profile menu
  Then the address is /#/explore and the explorer chunk loads
  And the dashboard's entry bundle contains no explorer code
```

```gherkin
Scenario: A view survives a reload
  Given the explorer showing wind gusts for KPAE and KNUW over 7 days
  When Wren reloads the page
  Then the same variable, stations and range are selected
```

## Mutation Testing Scope
- Web only. The pure helpers are covered by exhaustive Vitest tables, as for `verification/rank.ts` (TASK-0059).

## Hypothesis Invariant Properties
- In Vitest, `parseView(formatView(v))` equals `v` for every valid view.

## Scope & Architectural Invariants
- Target Bounded Context: `web`. Pure logic lives in `analytics` or `web/src/explore`; routes live in `composition` (ADR-0007).
- Estimated Implementation Diff: about 320 lines.
- No new dependencies. Charts are hand-made SVG (ADR-0016).
- No precise home position in any response, log or fixture (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- SPIKE-0074 (hash route; the budget measures only the entry chunk).

## Completion Evidence (2026-12-28)

Shipped in #78 (`feat(web): add the Data explorer shell behind #/explore`).

- **Prod (headless, site cookie, 2026-12-28).** `#/explore` loads the lazy explorer chunk with 0 CSP violations.
- **Bundle.** The budget test asserts that no explorer module is in the entry chunk. The explorer chunk is about 9 kB gzip.
- **Fix in #80.** Owner API reads now go through `apiFetch`, which refreshes an expired access token. Before that, a bare fetch would fail once the short-lived access cookie lapsed.
