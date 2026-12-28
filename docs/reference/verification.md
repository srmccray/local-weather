# Forecast Verification

How the site scores the forecasts it stores against what happened (PRD-0008, TASK-0057). The code is in `src/analytics/verification.py` (pure) and `src/composition/verify_job.py` (the job).

## What is scored

Each stored forecast hour is scored against the observation for the same hour:
- **Sources and models:** NWS `gridpoint`, plus every stored Open-Meteo model (`best_match`, `gfs_hrrr`, `ecmwf_ifs025`, `gem_hrdps_continental`).
- **Leads:** 24, 48 and 72 h only. The lead is `valid_at - issued_at` rounded to the whole hour (half-hours round up), the same rule retention uses (TASK-0034). Vintages older than 30 days keep exactly those leads, so pruned history still scores.
- **Window:** forecasts valid in the last 90 days.
- **Metrics,** per source, model and lead:
  - `mae_c`: the mean absolute error
  - `bias_c`: the mean of forecast minus observed, so positive means the source runs warm
  - `n`: the number of pairs

## Station matching

The observation for a `valid_at` hour is the last report in that UTC clock hour from the station the history uses for that local day. That station is the first of K0S9, KNUW and KPAE with 18 or more hourly reports, else the fullest one (`pick_station`, TASK-0025). One local day always uses one station, so a day's scores never mix airports.

The forecasts are for the Greenbank town point, but the observations come from an airport. Every score therefore includes the distance between the two, by the same amount for every source. `verification.json` lists the airports as `stations`, and the card says "scored against" them.

## Why 24 pairs

A cell is ranked only with at least 24 pairs (`min_pairs`), which is one day of hourly forecasts at that lead. With fewer, the cell is `pending`: it still reports `n`, but has no `rank`, so one lucky afternoon cannot top the table. Rank 1 is the lowest MAE among the ranked cells at that lead. Ties go to the source, then the model, in alphabetical order.

## The job

| Item | Value |
|---|---|
| Schedule | `verify`, `cron(30 11 * * ? *)` UTC (03:30 Pacific standard time), payload `{"job": "verify"}` |
| Reads | `forecast_vintages`/`forecast_hours` and the airport observations. It never writes them |
| Writes | `verification_scores` (migration `0011`), replacing the previous run, then `data/verification.json` |
| Serves | `GET /api/v1/verification`, the same stored run, for the owner |

`verification.json` holds the read-model envelope plus:
- `computed_at`
- `window` (`start`, `end`, `days_with_pairs`)
- `stations`
- `min_pairs`
- `temperature`: rows of `source`, `model`, `lead_h`, `mae_c`, `bias_c`, `n`, `rank` (or `null`) and `pending`

Observations began on 2026-12-25, so the full 90-day window is first reached around 2027-03-25. Until then `days_with_pairs` says how far it has got.
