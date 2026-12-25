---
id: 'TASK-0026'
title: "Compare today with normals and records"
status: Complete
prs: ["#52"]
created: 2026-12-24
target_bc: almanac
target_release: M6
slice_type: feat
persona: "Wren"
expected_lines: 390
dependencies:
  - TASK-0016
  - TASK-0025
governing_adrs:
  - ADR-0014
  - ADR-0022
governing_prds:
  - PRD-0007
governing_stories:
  - US-0026
mutation_scope:
  - src/almanac/climate.py
---

# TASK-0026: Compare today with normals and records

## Summary
Today against the 1991–2020 normal and the Coupeville records, as hero chips and a climate card with a month chart.

**Domain (`src/almanac/climate.py`, pure):**
- `departure(observed_c, normal_c)` returns the difference in °C. Callers display it in the owner's units, rounded after conversion, so a normal high of 46 °F and an observed 52 °F read `+6°F`.
- `records(rows)`: from the Coupeville days that share a month and day, the record high and record low, each with its year. A tie gives the most recent year, as NWS lists it, plus `tied: true`. It ignores days with no value, and returns `None` when fewer than 30 years have values.
- `beats(observed_c, record)` returns `high`, `low` or `None`, comparing in whole °F because Coupeville's records are whole °F.
- Feb 29 uses its own normal (ACIS publishes one) and only Feb 29 records.

**Storage and API:**
- `HistoryStore.same_day(source, month, day)` reads the Coupeville rows for one calendar date. That is about 125 rows, using the `(source, day)` key.
- Owner-only `GET /api/v1/climate/today?date=` returns:
  - `normal` (`tmax_c`, `tmin_c`, `precip_mm`), and `records`: high and low with `value_c`, `year` and `tied`
  - `station` (`USC00451783`, "Coupeville", period of record 1895–2020)
  - `observed` (today's rollup or the hero's `today`)
  - `departure_high_c`, `departure_low_c`
  - `new_record` (`high`, `low` or null)
- `climate.json` (new read model) carries the same shape for local today. It also carries `month`: this month's days with their high and low (from the `history.json` source rule) and the normal band.

**Web:**
- `Hero.tsx` adds chips from `climate.json`, such as `+6°F vs normal` (high) and `−2°F vs normal` (low), only when both values exist.
- `climate/ClimateCard.tsx`:
  - **Records:** `Normal 46° / 36°` and `Record 58° (1934) / 12° (1990)`, labelled "Coupeville, 1895–2020".
  - **Celebration:** `New record (old: 55°F, 1934)` when today beats one.
  - **Month chart:** an SVG of daily high–low bars against the shaded normal band, reusing the TASK-0018 scale.

**Docs:** `api-endpoints.md`, `collector.md` (`climate.json`), `web-frontend.md`, and the how-to.

## Problem Statement & Context
Records come from the long Coupeville record (ACIS) and are labelled with station name and period of record.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0026`](../../user_stories/accepted/us-0026-compare-today-with-normals-and-records.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Departure from normal is shown
  Given a normal high of 46 degF and an observed high of 52
  When the hero renders
  Then a chip reads `+6°F vs normal`
```

```gherkin
Scenario: Records come from the Coupeville period of record
  Given the recorded Coupeville history
  When the owner calls `GET /api/v1/climate/today` for a date
  Then the record high and low and their years match the Coupeville days for that month and day, labelled with the station and period of record
```

```gherkin
Scenario: A broken record is celebrated
  Given an observed high above the record for the date
  When the climate card renders
  Then it shows `New record (old: 55°F, 1934)`
```

## Mutation Testing Scope
- `src/almanac/climate.py` at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- The departure's sign matches the comparison for any observed/normal pair, and it is zero exactly when they are equal.
- The record high is at least every same-day value, and its year is one of the years holding that value.
- `beats` is `high` only when the observed value, rounded to whole °F, is above the record high, and likewise for `low`.

## Scope & Architectural Invariants
- Target bounded context: `almanac` (climate and the history store), with the read model in `ingestion`, the route in `composition` and the card in `web`.
  - **Drift reconciled:** the proposal named `src/analytics/climate.py`; it is `src/almanac/climate.py`, beside the TASK-0016 history.
- estimated_lines: 390.
- Touched source files stay strictly under 500 lines (ADR-0002).
- Depends on TASK-0025 for the rollups and the source rule. No new dependency.


- **Coupeville (USC00451783)** has observed days from 1895-11 to 2020-08 in prod: 37,696 with a high and 40,528 with precipitation. The station stopped reporting in 2020, so its records are a closed period of record and are labelled that way. The 366 normals are its 1991–2020 NCEI normals.
- **Why not ERA5 records:** reanalysis smooths extremes, so records from it would be modelled values presented as records. ERA5 still fills temperatures in the month chart, labelled as modelled (TASK-0025).

## Completion Evidence (2026-12-25)

Prod `climate.json` for 2026-12-25 has:
- the Coupeville 1991-2020 normal, 43/36 F (6.11/2.22 C)
- the record high of 15.0 C, tied, most recently in 2005
- the record low of -7.78 C in 1962, over 125 years labelled `1895–2019` (the station closed in 2020)
- our KPAE rollup as observed, so `departure_high_c` is +1.89 and no new record
- `month` with 25 days

`GET /api/v1/climate/today` serves the same shape. The hero chip reads "+3°F vs normal", and the ClimateCard shows the normal, the records and this month's bars against the normal band. Mutation: `almanac.climate` 97%. Deployed from #52 on 2026-12-25 (the deploy job succeeded at 15af8b1, and prod `alembic_version` is `0010`). CI passed pytest, Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
