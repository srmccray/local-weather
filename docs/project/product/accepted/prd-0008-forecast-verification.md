---
id: '0008'
title: Forecast Verification
status: Accepted
created: 2026-12-24
target_persona: Wren
component: analytics
---

# PRD-0008 — Forecast Verification

## Who this is for

- **Wren**: knowing which forecast source to trust for this house.

## What the person cannot do today

- Forecast vintages will be collected (PRD-0004) but nothing scores them.

## What good looks like

1. Accuracy and bias by source and lead time from stored vintages versus observations.

## What this does not do

- Training custom forecast models.

## Checkable Outcomes

1. After 90 days, MAE and bias are reported for temperature at 24/48/72 h leads for each source.

## Linked User Stories

- [`US-0057`: Score temperature forecasts by source and lead time](../../user_stories/accepted/us-0057-score-temperature-forecasts-by-source-and-lead-tim.md)
- [`US-0058`: Score rain forecasts with a Brier score](../../user_stories/accepted/us-0058-score-rain-forecasts-with-a-brier-score.md)
- [`US-0059`: Render the "Who forecasts my house best?" card](../../user_stories/accepted/us-0059-render-the-who-forecasts-my-house-best-card.md)

## Candidate Slices (filed 2026-12-25 as TASK-0057 to TASK-0059)

- **Score forecast accuracy by source and lead time** (task): Join forecast vintages to observed outcomes and report MAE/bias for temperature and Brier score for rain by source (NWS, HRRR, GFS, ECMWF) and lead time; render a `Who forecasts my house best?` card.
