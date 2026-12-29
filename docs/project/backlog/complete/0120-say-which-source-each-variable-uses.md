---
id: 'TASK-0120'
title: "Say which source each variable uses"
status: Complete
prs: ["#103"]
created: 2026-12-28
target_bc: web
target_release: M18
slice_type: feat
persona: "Wren"
expected_lines: 220
dependencies:
  - TASK-0119
governing_adrs:
  - ADR-0035
  - ADR-0034
  - ADR-0003
governing_prds:
  - PRD-0019
governing_stories:
  - US-0120
mutation_scope: []
---

# TASK-0120: Say which source each variable uses

## Summary
The UI (ADR-0035 §6):

- **The 48-hour card.** One line under the headline: "Temperature from ECMWF, best over the last 90 days, corrected −0.5°". Or, while NWS is in use: "Temperature from NWS: 3 of 14 days scored".
- **The verification card.** An "In use" badge on the selected row for each variable, with the reason.
- **The Forecast setting.** A Display row in the profile menu, **Best** or **NWS**, saved per device.
  - NWS draws `temperature_nws_c`, `precip_probability_nws_pct` and the days' NWS highs and lows.
  - It fits like the other controls and is covered by `menu-fit.spec.ts`.

**Docs:** the dashboard how-to ("Where the forecast comes from") and the web-frontend reference.

## Problem Statement & Context
The choice must be visible and reversible (PRD-0019 §3, §4).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest: the line for each selection state, and the setting's storage.
- Playwright:
  - with fixtures where ECMWF is selected, the line and the badge
  - choosing NWS redraws the 48 hours and the 7 days from the NWS values
  - axe in both themes
  - the menu-fit guard with the new row

## Acceptance Criteria

```gherkin
Scenario: The card says which source is in use
  Given ECMWF is selected for temperature
  When I open the 48 hours
  Then it says "Temperature from ECMWF, best over the last 90 days"
  And choosing NWS in the profile menu draws the NWS temperatures
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; checked in Vitest and Playwright.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 220 lines.
- No new dependencies (ADR-0016). Settings stay per device in `localStorage`.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [ADR-0035](../../adrs/accepted/adr-0035-best-model-forecast-selection.md).

## Completion Evidence (2026-12-29)

- **Merged:** #103 (cfbd7c9).
- **Web:** the Forecast setting (Best/NWS), the provenance lines and the "In use" badge are live.
- **Tests:** Vitest 787; Playwright 294 in each zone.
