---
id: 'TASK-0083'
title: "Add soil temperature and the Garden card"
status: Complete
prs: ["#82"]
created: 2026-12-27
target_bc: web
target_release: M11
slice_type: feat
persona: "Wren"
expected_lines: 360
dependencies:
  - TASK-0082
governing_adrs:
  - ADR-0029
  - ADR-0014
  - ADR-0021
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0012
governing_stories:
  - US-0083
mutation_scope: []
---

# TASK-0083: Add soil temperature and the Garden card

## Summary
Soil temperature and the card (ADR-0029 §4):

- **Provider.** `soil_temperature_6cm` joins the Open-Meteo hourly request at the town point. It is a nullable `soil_temp_6cm_c` on forecast hours (migration), and the recorded fixture is updated.
- **`garden.json`** gains `soil`: the current hour's value and 7 daily means computed from the hours.
- **Web.**
  - A Garden card in the Climate section shows:
    - degree days to date against normal ("120 GDD, 15 ahead of normal")
    - chill hours since November 1 (estimated hours noted)
    - 6 cm soil temperature now, with a 7-day strip
  - Units follow the owner's settings. Each value has a text equivalent, and the strip has a table.
  - The card handles missing data like the other cards.

**Docs:** a web-frontend row and the how-to "Read the Garden card".

## Problem Statement & Context
Planting by soil temperature beats planting by the calendar (PRD-0012). Open-Meteo provides 6 cm soil temperature at no cost, behind the existing provider port (SPIKE-0080).

## Definition of Done (Blackbox Frontdoor TDD)
- Provider fixture test: the new variable is requested and stored, through the collector frontdoor, with no live network (ADR-0020).
- Vitest: card text for ahead, behind and no normal, in °F and °C.
- Playwright: the card with a fixture `garden.json`, axe in both themes, and the 320 px / 200 % reflow check.

## Acceptance Criteria

```gherkin
Scenario: The Garden card shows the season and the soil
  Given garden.json with degree days, chill hours and soil temperature
  When Wren opens the dashboard
  Then the Garden card shows each number in the owner's units, with its normal where one exists
  And the card passes axe in both themes
```

## Mutation Testing Scope
- None: no new domain module (UI and provider wiring only).

## Hypothesis Invariant Properties
- none beyond the provider fixture; card text is table-tested.

## Scope & Architectural Invariants
- Target Bounded Context: `web`. `forecasts` does not import `almanac` (ADR-0014); composition wires them.
- Estimated Implementation Diff: about 360 lines.
- No new dependencies (ADR-0016). Provider requests stay at the town point (ADR-0021). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0080](../complete/0080-spike-choose-frost-rules-garden-sources-and-planner-rules.md) and ADR-0029.

## Completion Evidence (2026-12-28)

Shipped in #82 (`feat(web): add soil temperature and the Garden card`).

- **Prod check (2026-12-28 16:33 UTC).** Soil reads 5.4 °C now, with 7 daily means from 4.8 to 6.9 °C. It was null at 06:33, because the stored vintage predated migration 0013, and filled at the next Open-Meteo fetch as expected.
- **Tests.** Vitest for the card's wording, and Playwright with axe and the table alternative.
