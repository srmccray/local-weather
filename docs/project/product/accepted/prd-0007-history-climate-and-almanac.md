---
id: '0007'
title: History, Climate and Almanac
status: Accepted
created: 2026-12-24
target_persona: Wren
component: analytics
---

# PRD-0007 — History, Climate and Almanac

## Who this is for

- **Wren**: answers to `is this normal?`, `how wet is this winter?` and `when was it last this cold?`.

## What the person cannot do today

- No local history; Seattle statistics do not describe the Olympic rain shadow on central Whidbey.

## What good looks like

1. Backfilled history (ERA5, ACIS Coupeville, CoCoRaHS Greenbank), daily rollups in local time, normals and records, water-year rain.

## What this does not do

- Climate-change attribution or scientific publication.

## Checkable Outcomes

1. Daily rollups exist for every day since accumulation began plus the backfilled period.
2. Water-year precipitation and percent of normal are shown from October 1.

## Linked User Stories

- [`US-0016`: Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge](../../user_stories/accepted/us-0016-backfill-history-from-era5-acis-coupeville-records.md)
- [`US-0025`: Roll up daily summaries and render a calendar heatmap](../../user_stories/accepted/us-0025-roll-up-daily-summaries-and-render-a-calendar-heat.md)
- [`US-0026`: Compare today with normals and records](../../user_stories/accepted/us-0026-compare-today-with-normals-and-records.md)
- [`US-0027`: Track water-year precipitation against normal](../../user_stories/accepted/us-0027-track-water-year-precipitation-against-normal.md)
- [`US-0050`: Prefer modelled history over a partial observed day](../../user_stories/accepted/us-0050-prefer-modelled-history-over-a-partial-observed-da.md)

## Implementing Backlog Tasks

- [`TASK-0016`: Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge](../../backlog/complete/0016-backfill-history-from-era5-acis-coupeville-records-and-the-g.md)
- [`TASK-0025`: Roll up daily summaries and render a calendar heatmap](../../backlog/complete/0025-roll-up-daily-summaries-and-render-a-calendar-heatmap.md)
- [`TASK-0026`: Compare today with normals and records](../../backlog/complete/0026-compare-today-with-normals-and-records.md)
- [`TASK-0027`: Track water-year precipitation against normal](../../backlog/complete/0027-track-water-year-precipitation-against-normal.md)
