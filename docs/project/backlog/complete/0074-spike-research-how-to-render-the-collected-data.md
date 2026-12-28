---
id: SPIKE-0074
title: 'SPIKE: Research how to render the collected data, and choose the Data Explorer views'
status: Graduated
prs: ["#76"]
dependencies: []
governing_adrs:
- ADR-0016
- ADR-0021
governing_prds:
- PRD-0016
governing_stories: []
target_bc: web
target_release: M10
hypothesis: A handful of fixed, hand-drawn SVG views over a bucketed, range-limited owner API lets Wren chart any stored variable in three interactions, without a charting dependency and without growing the dashboard's entry bundle.
timebox: 1d
persona: Wren
slice_type: spike
---

# SPIKE-0074: Research how to render the collected data, and choose the Data Explorer views

## Hypothesis
A handful of fixed, hand-made SVG views over a bucketed, range-limited owner API lets Wren chart any stored variable for any station in three interactions or fewer. It needs no charting dependency (ADR-0016) and leaves the dashboard's entry bundle unchanged.

## Method (timebox 1 day, 2026-12-27)
1. **Size the store.** Row counts by source, station and run status in prod, counts only, with no values or coordinates.
2. **Survey visualisation patterns** for multi-source weather time series:
   - small multiples
   - horizon charts
   - min/max downsampling
   - calendar heatmaps
   - coverage (nullity) matrices
   - wind roses
   - forecast-against-observed plots
3. **Check accessibility guidance** for interactive SVG charts.
4. **Check the constraints:**
   - the performance budget (TASK-0073)
   - the edge paths (`/data/*` is already the read models)
   - which stored payloads carry the home coordinates (ADR-0021)

## Findings: the data
- **Observations.** Four stations in about three days:
  - C1035 reports every 6 minutes, about 230 rows a day, or about 84,000 a year.
  - KPAE, K0S9 and KNUW report hourly or less.
  - A year of every station is roughly 120,000 rows. That is too many points to send to a phone chart, but trivial for the database to bucket.
- **Daily history** is the deep record:
  - ACIS Coupeville from 1895 (45,595 days)
  - ERA5 from 1940 (31,766)
  - CoCoRaHS Greenbank from 2011 (5,658)
  - the `nws-observed` rollups from December 2026

  Long-range views should read this table, not the observations.
- **The run ledger** (`ingestion_runs`) has about 140 runs a day across 10 providers. Every run has succeeded so far, so the coverage view's acceptance needs a fixture gap rather than prod data.
- **Forecast vintages** come from 5 source/model pairs (about 9,400 forecast hours so far). PRD-0008's `verification.json` already scores them.

## Findings: patterns
- **Small multiples beat overlaid lines for comparison across series.** Separate charts per series are generally more efficient when comparing across series with a large visual span (Javed, McDonnel and Elmqvist).
  - **Horizon charts** help only when each chart must be very short, and their bands carry a learning cost: time and error rise with the number of bands (Heer, Kong and Agrawala, CHI 2009).
  - The Data page has room for 80 to 120 px panels, so it uses **one panel per variable, with up to 4 stations per panel**. Each station is told apart by colour, dash and a direct end label. There are no horizon charts.
- **Bucket on the server, about one bucket per pixel column.** M4 keeps, per pixel column, the first, last, minimum and maximum, which is enough for an error-free line rendering. Buckets near a pixel wide look almost identical to the full chart.
  - The API returns `min`, `max`, `mean`, `first`, `last` and `n` per bucket.
  - The chart draws a min/max band with the mean line.
  - When a range has fewer points than buckets, the API returns raw points.
- **Overview and detail.** A thin overview strip of the whole range with a brush, and the panels showing the brushed window. The brush is keyboard operable (arrows move it, Shift with an arrow resizes it, Home and End jump to the ends). The window is kept in the URL.
- **A coverage matrix**, provider rows by time columns, as in nullity-matrix tools. Status is shown by colour *and* glyph (✕ failed, ◐ late, blank for none expected, · for missed), so it passes WCAG 1.4.1. It answers "where are the gaps" at a glance.
- **A calendar heatmap** of daily history per variable. It reuses TASK-0025's `history/calendar.ts` bins over any year from 1895.
- **A wind rose:** 16 sectors by 4 speed bins from observations, with calms counted separately. A table is its equivalent.
- **Forecast against observed by lead** is already PRD-0008's card. The explorer links to it rather than drawing a second one, so that slice is dropped.
- **Accessibility.** Every chart has an adjacent data table (WCAG 1.4.1 and the TanStack and mgifford guidance), and every pointer interaction also works from the keyboard (WCAG 2.1.1).

## Findings: constraints
- **Route.** `/data/*` is the read-model path, and the edge has no SPA fallback for new paths. The page is a hash route, `/#/explore?…`, so it needs no edge change and the gate covers it unchanged.
- **Bundle.** The budget test measures only the entry chunk's JS and CSS. A `React.lazy` chunk loaded on `#/explore` keeps the dashboard unchanged. The test gains an assertion that no explorer module is in the entry.
- **Location privacy.** Archived provider payloads echo the request position:
  - NWS `/points/{lat},{lon}`
  - the Open-Meteo `latitude`, `longitude` and `elevation`
  - CO-OPS and AirNow query strings

  The raw viewer and CSV export pass every record through one redactor. It drops those keys, rewrites coordinate-bearing URLs, and fails closed on any value equal to the configured home coordinates to 3 or more decimals.
- **Database wake.** Neon scales to zero, so a first query may take a second or two. Owner-only use makes this acceptable. Responses are `Cache-Control: private, max-age=60`.

## Decision
Graduated into [ADR-0028](../../adrs/accepted/adr-0028-data-explorer-views-and-query-api.md), and into TASK-0075 to TASK-0079 (Group Q):

| Slice | What | Task |
|---|---|---|
| Q1 | Series and coverage query API | TASK-0075 |
| Q2 | Data page shell: hash route, lazy chunk, pickers, URL state | TASK-0076 |
| Q3 | Small-multiple time series with brush, and the coverage matrix | TASK-0077 |
| Q4 | Calendar heatmap and wind rose | TASK-0078 |
| Q5 | Raw record viewer and CSV export with the location redactor | TASK-0079 |

## Sources
- Heer, Kong and Agrawala, [Sizing the Horizon](https://idl.uw.edu/papers/horizon) (CHI 2009)
- Javed, McDonnel and Elmqvist, [Graphical perception of multiple time series](https://cs.au.dk/~elm/pdf/multilinevis.pdf)
- Jugel et al., [M4: a visualization-oriented time series data aggregation](https://datavis.cs.columbia.edu/files/papers/m4.pdf)
- [Optimising large data set visualisations with M4](https://blog.ag-grid.com/optimizing-large-data-set-visualisations-with-the-m4-algorithm/)
- [Charts and graphs accessibility best practices](https://mgifford.github.io/ACCESSIBILITY.md/examples/CHARTS_GRAPHS_ACCESSIBILITY_BEST_PRACTICES.html)
- [TanStack Charts accessibility guide](https://tanstack.com/charts/v0/docs/guides/accessibility.md)
