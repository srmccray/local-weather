---
id: '0016'
title: Data Explorer
status: Accepted
created: 2026-12-27
target_persona: Wren
component: web
---

# PRD-0016 — Data Explorer

## Who this is for

- **Wren**: curious about the data the collector has gathered since December 2026. Every station, provider and forecast vintage, not just the summaries the cards show.
- **Dev**: wants to see coverage, gaps and provider quirks at a glance while debugging.

## What the person cannot do today

- The dashboard shows curated read models only. The observation store, forecast vintages and payload archive (`observation-store.md`, `payload-archive.md`) can be reached only through the AWS console or the CLI.
- There is no way to see which providers delivered on which runs, where the gaps are, or how two stations compare.

## What good looks like

1. **A Data tab or page** (owner-only, behind the same sign-in), linked from the section nav or profile menu.
2. **Visually useful views**, chosen by research rather than habit:
   - small-multiple time series per variable and station, with zoom and brush
   - a coverage timeline (provider by run, coloured by success, late or failed)
   - a calendar heatmap per variable
   - a wind rose
   - forecast-against-observed scatter by lead time, linking to PRD-0008
   - a raw view of any stored record or payload with its provenance
3. **Export**: CSV of what is on screen.

## What this does not do

- Public access to raw data, or any precise home location in any view or export (ADR-0021).
- A general BI tool. The views are fixed and purposeful.

## Checkable Outcomes

1. From the Data page, Wren can chart any stored variable for any station over any range in the store in 3 interactions or fewer. The chart is keyboard operable and has a table equivalent.
2. The coverage timeline shows a known fixture gap (a provider failing for 3 runs) as 3 marked cells.
3. Raw views and exports never include the precise home coordinates. A test scans every exported field.
4. The page stays inside the performance budget: data is fetched on demand, and the dashboard's own bundle does not grow.

## Linked User Stories

- [`US-0075`: Query any stored series and the run coverage](../../user_stories/accepted/us-0075-query-any-stored-series-and-the-run-coverage.md)
- [`US-0076`: Open the Data page from the profile menu](../../user_stories/accepted/us-0076-open-the-data-page-from-the-profile-menu.md)
- [`US-0077`: Chart a variable across stations, and see the gaps](../../user_stories/accepted/us-0077-chart-a-variable-across-stations-and-see-the-gaps.md)
- [`US-0078`: See a year as a calendar, and the wind as a rose](../../user_stories/accepted/us-0078-see-a-year-as-a-calendar-and-the-wind-as-a-rose.md)
- [`US-0079`: Inspect any stored record, and export what is on screen](../../user_stories/accepted/us-0079-inspect-any-stored-record-and-export-what-is-on-sc.md)

## Candidate Slices (filed on acceptance, 2026-12-27)

SPIKE-0074 graduated these into TASK-0075 to TASK-0079 and ADR-0028. The forecast-against-observed view is left to PRD-0008's card.


- **SPIKE: research how to render the collected data** (spike): survey visualisation patterns for multi-source weather time series (small multiples, horizon charts, calendar heatmaps, coverage matrices, wind roses, forecast-against-observed plots). Check what hand-made SVG can do within ADR-0016, and prototype the two strongest on recorded data. Write an ADR for the views and the query API.
- **Series and coverage query API** (task): owner-only `GET /api/v1/series` and `GET /api/v1/coverage`, paginated and range-limited, with contract tests on fixture stores.
- **Data page shell and lazy route** (task): a separate lazily loaded chunk with variable, station and range pickers, and a URL that holds the view.
- **Time-series and coverage views** (task): the views the spike chooses, each with a table equivalent and axe in both themes.
- **Raw record viewer and CSV export** (task): provenance for any point, plus export with a location-field scan.
