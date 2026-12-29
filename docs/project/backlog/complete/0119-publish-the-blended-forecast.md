---
id: 'TASK-0119'
title: "Publish the blended forecast"
status: Complete
prs: ["#103"]
created: 2026-12-28
target_bc: forecasts
target_release: M18
slice_type: feat
persona: "Wren"
expected_lines: 240
dependencies:
  - TASK-0118
governing_adrs:
  - ADR-0035
  - ADR-0018
  - ADR-0009
governing_prds:
  - PRD-0019
governing_stories:
  - US-0119
mutation_scope:
  - src/forecasts/blend.py
---

# TASK-0119: Publish the blended forecast

## Summary
The blend (ADR-0035 §5, §6):

- **`forecasts/blend.py` (pure).** `blend(nws, selected, choices)` returns a `Vintage`-shaped series and a count of filled hours per variable.
  - Each hour's temperature is the selected value minus the bias.
  - Rain chance is the selected value.
  - Every other field is NWS's.
  - Where the selected source has no value, NWS's value is used and the hour is counted.
- **Publishing.** `publish_read_models` reads `forecast_selection` and the selected vintages, and passes the blend to `render()`.
  - `hourly.json` hours keep `temperature_nws_c` and `precip_probability_nws_pct`.
  - `daily.json` days keep `high_nws_c` and `low_nws_c`.
  - Both gain `selection`.
  - `now.json`'s summary and the frost note use the blend.
- **OpenAPI.** The generated types are regenerated.

**Docs:** the read-models reference.

## Problem Statement & Context
The 48 hours, the 7 days and the summary use one fixed vintage (SPIKE-0116).

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd through `collect()` with stored fixtures:
  - Source B beating A on temperature draws B's temperatures, and A's rain chance where A wins.
  - With no selection, the documents are unchanged except for the NWS fields and `selection: NWS`.
- Hypothesis (PRD-0019 outcome 3): every published hour equals the selected value minus the stated bias, or the NWS value, and nothing else.

## Acceptance Criteria

```gherkin
Scenario: The 48 hours draws the chosen temperatures
  Given ECMWF is selected for temperature with a bias of +0.5 °C
  When the read models are published
  Then each hour of the 48 hours is ECMWF minus 0.5 °C, or NWS where ECMWF has no value
  And NWS values are kept beside them
```

## Mutation Testing Scope
- `src/forecasts/blend.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- no unexplained mix; filled hours counted exactly; non-selected fields are NWS's.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts`.
- Estimated Implementation Diff: about 240 lines.
- Read models are still written in the collector's session (ADR-0018). No new dependencies (ADR-0016).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002); `ingestion/read_models.py` is near the limit, so the new fields go in a helper module.

## Research Notes
- [ADR-0035](../../adrs/accepted/adr-0035-best-model-forecast-selection.md).

## Completion Evidence (2026-12-29)

- **Merged:** #103 (525670a).
- **Prod:** 21 collection runs succeeded and none failed in the 3 h after the deploy.
- **Tests:** the blended-forecast BDD through `collect()`. Mutation testing killed 56 of 57.
