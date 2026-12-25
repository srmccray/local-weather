---
id: 'TASK-0027'
title: "Track water-year precipitation against normal"
status: Complete
prs: ["#52"]
created: 2026-12-24
target_bc: almanac
target_release: M6
slice_type: feat
persona: "Wren"
expected_lines: 340
dependencies:
  - TASK-0016
  - TASK-0025
governing_adrs:
  - ADR-0014
  - ADR-0022
governing_prds:
  - PRD-0007
governing_stories:
  - US-0027
mutation_scope:
  - src/almanac/water_year.py
---

# TASK-0027: Track water-year precipitation against normal

## Summary
Cumulative rain since October 1 (the Pacific Northwest water year) against the normal accumulation, with `% of normal to date` and the wettest and driest years for context.

**Domain (`src/almanac/water_year.py`, pure):**
- `water_year_start(day)` is October 1 of the same year from October on, else of the year before. `water_year(day)` is the year it ends in, as USGS numbers them.
- `accumulate(days)` turns daily totals into a cumulative series. A missing day adds nothing and is counted in `missing_days`.
- `normal_to_date(normals, day)` is the cumulative Coupeville 1991–2020 normal from October 1 through `day`, with Feb 29's normal only in leap years.
- `percent_of_normal(observed, normal)` returns a whole percent, or `None` when the normal is zero.
- `extremes(years)`: the wettest and driest complete water years. A year is complete when at least 95% of its days have a value. It also gives this year's to-date rank among the same Oct 1–to-date window of those years ("3rd wettest of 119").

**API and read model:**
- Each day's rain uses the TASK-0025 rule: CoCoRaHS Greenbank, else `nws-observed`, else ERA5 (modelled). The response counts the days from each source, so a mixed series is visible.
- Owner-only `GET /api/v1/climate/water-year?date=` returns:
  - `water_year`, `start`, `series` (date, `cumulative_mm`, `normal_mm`, `source`)
  - `total_mm`, `normal_to_date_mm`, `percent_of_normal`, `sources`
  - `context`: wettest and driest with year and total, `rank` and `of`, labelled "Coupeville, 1896–2020"
- `climate.json` gains `water_year`, the same shape for local today.

**Web (`climate/WaterYearCard.tsx`):**
- Two lines, the cumulative rain and the dashed normal accumulation, in in or mm by the unit toggle.
- The headline reads `14.2 in since Oct 1 · 120% of normal`.
- The context line reads "3rd wettest of 119 water years at Coupeville (wettest 1997: 31.8 in)".
- A note gives the days per source.

**Docs:** `api-endpoints.md`, `collector.md`, `web-frontend.md`, and the how-to.

## Problem Statement & Context
Central Whidbey sits in the Olympic rain shadow; local rain totals differ a lot from Seattle and are a top question for the owner.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0027`](../../user_stories/accepted/us-0027-track-water-year-precipitation-against-normal.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Water year resets on October 1
  Given daily rainfall through September 30 and on October 1
  When the water-year endpoint is called for October 1
  Then the cumulative total equals October 1 rainfall only
```

```gherkin
Scenario: Rain falls back through the sources
  Given CoCoRaHS rain on some days and only ERA5 on others
  When the water-year endpoint is called
  Then each day's source is reported and the totals add up across them
```

```gherkin
Scenario: Percent of normal is reported
  Given 12.0 in observed and 10.0 in normal to date
  When the card renders
  Then it reads `120% of normal`
```

## Mutation Testing Scope
- `src/almanac/water_year.py` at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- For any non-negative daily input, the cumulative series is non-decreasing and ends at the sum of the present days.
- `water_year_start(day) <= day`, it is always an October 1, and the day falls before the next October 1.
- `percent_of_normal` is 100 when observed equals normal, and it is monotonic in observed.
- The rank is between 1 and the number of complete years plus one.

## Scope & Architectural Invariants
- Target bounded context: `almanac`, with the read model in `ingestion`, the route in `composition` and the card in `web`.
  - **Drift reconciled:** the proposal named `src/analytics/water_year.py`; it is `src/almanac/water_year.py`.
- estimated_lines: 340.
- Touched source files stay strictly under 500 lines (ADR-0002).
- Depends on TASK-0025 (the source rule) and TASK-0026 (`climate.json`). No new dependency.


- **CoCoRaHS** readings are 24-hour totals taken in the morning and filed under that date, which is how ACIS serves them; they are used as filed. Greenbank's gauge has rain on about half the days since 2011, so the fallback matters.
- **Context years** come from Coupeville because its record is observed and long. Water years 1896 to 2020 that pass the 95% rule are the comparison set; the exact count comes from the data.

## Completion Evidence (2026-12-25)

Prod `climate.json` `water_year` for water year 2027, through 2026-12-25:
- 270.1 mm against a normal to date of 184.58 mm, which is 146% (the card reads "10.6 in since Oct 1 · 146% of normal")
- 2 missing days
- days by source: CoCoRaHS Greenbank 45, ERA5 38, `nws-observed` 1
- among Coupeville's 101 complete water years (1898-2019), this year so far ranks 5th wettest; the wettest year was 1997 (727.2 mm) and the driest 1958 (341.9 mm)

The totals are aggregated in SQL. Mutation: `almanac.water_year` 92%. Deployed from #52 on 2026-12-25 (the deploy job succeeded at 15af8b1, and prod `alembic_version` is `0010`). CI passed pytest, Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
