---
id: 'TASK-0098'
title: "Shorten the alert banner"
status: Complete
prs: ["#90"]
created: 2026-12-28
target_bc: web
target_release: M14
slice_type: fix
persona: "Wren"
expected_lines: 80
dependencies: []
governing_adrs:
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0015
governing_stories:
  - US-0098
mutation_scope: []
---

# TASK-0098: Shorten the alert banner

## Summary
**F4 (medium; Nielsen: aesthetic and minimalist design, match with the real world).** The banner shows the event in bold, then the NWS headline, which repeats the event and its dates ("Coastal Flood Advisory issued December 25 at 2:13PM PST until December 26 at 2:00PM PST by NWS Seattle WA"). Show the event, the local end time from `untilText`, and the area; keep the full headline in the dialog.

Touches: `web/src/AlertBanner.tsx`, `web/src/lib/alerts.ts`.

**Docs:** the web-frontend row for each touched card.

## Problem Statement & Context
Found by the UX review ([SPIKE-0094](../complete/0094-spike-review-the-dashboard-against-peer-apps.md), [the review](../../../explanation/ux-review-2027.md)).

## Definition of Done (Blackbox Frontdoor TDD)
Vitest: a pure `bannerText` for an alert with and without an end, and with a headline that repeats the event. Playwright: the banner text, the dialog still holding the full headline, axe.
- Both full e2e runs pass (local and `TZ=UTC`), the lab budget unchanged.

## Acceptance Criteria

```gherkin
Scenario: The banner names the alert once
  Given a Coastal Flood Advisory ending at 2 PM tomorrow
  When Wren reads the banner
  Then it reads the event once with "until 2 PM tomorrow"
  And the NWS headline's repeated event name and issuing office are not shown
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; the pure helpers are table-tested in Vitest.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 80 lines.
- No new dependencies (ADR-0016). The Tideline identity stands (ADR-0027).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence (2026-12-28)

Shipped in #90 (`fix(web): shorten the alert banner`). Deployed by the main-branch pipeline on 2026-12-28.

- **Tests.** Vitest for `bannerArea`, the banner without the headline, and the dialog with it. Playwright for the dashboard banner.
