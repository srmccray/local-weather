# Forecast Verification

How the site scores the forecasts it stores against what happened (PRD-0008, TASK-0057). The code is in `src/analytics/verification.py` and `src/analytics/rain_verification.py` (pure) and `src/composition/verify_job.py` (the job).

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

## Rain: the Brier score (TASK-0058)

Rain chance is scored the way forecasters are scored (`src/analytics/rain_verification.py`):

- **Pairs.** Every forecast hour with a probability of precipitation (PoP), at a lead of 24, 48 or 72 h, is matched to the same observed hour as temperature. p is the PoP as a fraction, clamped to 0–1.
- **Outcome.** o is 1 when that hour's `precip_last_hour_mm` is at least **0.25 mm**, a measurable 0.01 in, and 0 otherwise. A trace below that counts as dry.
- **Dry hours count (TASK-0117).** The NWS API leaves `precipitationLastHour` empty when a METAR has no precipitation group, so a dry hour looked the same as an unreported one, and the scores counted almost only wet hours.
  - A **routine METAR** carries a sea-level pressure group (`SLPnnn` or `SLPNO`); a SPECI does not.
  - An automated station with a precipitation sensor (`AO2` or `AO2A`) puts `Prrrr` in every routine report when any precipitation fell (`P0000` for a trace), and `PNO` when the gauge is out.
  - So the NWS normalizer (`routine_dry` in `src/providers/nws_normalize.py`) records **0 mm** for a routine `AO2` report with neither. SPECIs, manual reports, `AO1` stations and the five-minute reports with no raw message stay unreported.
  - An hour's rain is its **largest** report (`hourly_rain` in `src/almanac/rollups.py`), not its last. A five-minute report after the routine METAR carries no rain, and a SPECI only counts from the last routine report. The daily rollups use the same rule.
  - Only reports collected from TASK-0117 on are read this way; older hours stay as they were stored.
- **Brier score:** the mean of (p − o)², from 0 (perfect) to 1 (certain and wrong every hour).
- **Skill:** `1 - brier / climatology`. Climatology is the Brier score of always forecasting the cell's own base rate b, which is b(1 − b). Positive skill beats "the usual chance", 0 matches it, and negative is worse. Skill is `null` when every hour was alike, all wet or all dry, because there is nothing to beat.
- **Pending.** A rain cell needs 24 pairs and at least 3 wet hours, so a dry spell is `pending` rather than looking perfect. Rank 1 is the lowest Brier among each lead's cells that are not pending.
- **Left out:**
  - Sources and models that never carry a PoP are listed under `rain_not_scored`.
  - Forecast hours whose observed hour had no precipitation report are skipped and counted in `rain_skipped_hours`.

`verification.json` and `GET /api/v1/verification` carry `rain` rows: `source`, `model`, `lead_h`, `brier`, `skill`, `n`, `wet`, `rank` and `pending`.

## How the forecast source is chosen (TASK-0118, ADR-0035)

After scoring, the job chooses the source the site shows for each variable (`src/analytics/selection.py`, pure). The choice is stored in `forecast_selection` (migration `0015`), one row per variable, so it changes at most once a night.

- **Variables.** `temperature` by 24 h MAE and `rain_chance` by 24 h Brier score. Every other variable stays on NWS gridpoint.
- **Candidates.** Every scored source and model except Open-Meteo `best_match`, which only resolves to another model (it scored exactly as `gfs_hrrr`, SPIKE-0116).
- **Eligible.** The candidate's 24 h cell is ranked, the window has at least **14 days** with pairs, and its newest vintage was issued within **12 h** and carries the variable at least **48 h** ahead.
- **Hysteresis.** Last night's choice is kept unless an eligible challenger beats it by at least **0.2 °C** MAE or **0.01** Brier. A tie goes to the name, so NWS keeps a tie.
- **Bias.** For temperature, the chosen cell's 24 h bias is subtracted when it is at least 0.3 °C in size, capped at ±2 °C. Rain chance is never shifted.
- **Fallback.** With fewer than 14 days scored, or nothing eligible, NWS is used with `fallback: true` and a reason: "3 of 14 days scored", "no source has enough scored hours yet" or "no better source has a fresh forecast". NWS can also win on its own scores; then `fallback` is `false`.

`verification.json` and `GET /api/v1/verification` carry `selection`: one entry per variable with `variable`, `source`, `model`, `bias_c`, `reason` and `fallback`.

## The job

| Item | Value |
|---|---|
| Schedule | `verify`, `cron(30 11 * * ? *)` UTC (03:30 Pacific standard time), payload `{"job": "verify"}` |
| Reads | `forecast_vintages`/`forecast_hours` and the airport observations. It never writes them |
| Writes | `verification_scores` (migration `0011`), replacing the previous run; `forecast_selection` (migration `0015`); then `data/verification.json` |
| Serves | `GET /api/v1/verification`, the same stored run, for the owner |

`verification.json` holds the read-model envelope plus:
- `computed_at`
- `window` (`start`, `end`, `days_with_pairs`)
- `stations`
- `min_pairs`
- `temperature`: rows of `source`, `model`, `lead_h`, `mae_c`, `bias_c`, `n`, `rank` (or `null`) and `pending`
- `rain`, `rain_not_scored` and `rain_skipped_hours` (TASK-0058, above)
- `selection` (TASK-0118, above)

Observations began on 2026-12-25, so the full 90-day window is first reached around 2027-03-25. Until then `days_with_pairs` says how far it has got.
