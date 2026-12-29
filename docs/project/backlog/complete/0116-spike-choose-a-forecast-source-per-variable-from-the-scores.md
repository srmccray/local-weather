---
id: SPIKE-0116
title: 'SPIKE: Choose a forecast source per variable from the scores'
status: Graduated
prs: ["#102"]
dependencies: []
governing_adrs:
- ADR-0020
- ADR-0009
governing_prds:
- PRD-0019
governing_stories: []
target_bc: forecasts
target_release: M18
hypothesis: The nightly verification scores can choose the temperature source the site shows, with a bias shift, a minimum of paired days and hysteresis, without a new model, a new provider or a new dependency; rain chance can follow once dry hours are scored.
timebox: 1d
persona: Wren
slice_type: spike
---

# SPIKE-0116: Choose a forecast source per variable from the scores

## Hypothesis
The nightly verification scores (TASK-0057, TASK-0058) can choose the temperature source the site shows. The rule needs a bias shift, a minimum of paired days and hysteresis, but no new model, provider or dependency. Rain chance can follow once dry hours are scored.

## Method (timebox 1 day, 2026-12-28)
1. **The code paths.**
   - `analytics/verification.py`: temperature MAE and bias per source, model and lead.
   - `analytics/rain_verification.py`: Brier and skill.
   - `ingestion/read_models.py`: `hourly.json`, `daily.json` and `now.json`, all from one `nws/gridpoint` vintage.
   - The nightly `verify` job.
2. **Prod data, counts and scores only.**
   - The `verification_scores` rows at the 24 h lead.
   - Which variables each stored model carries.
   - How often each station reports precipitation.
   No coordinates or addresses were read (ADR-0021).

## Findings
- **Too few pairs yet.** The window holds 3 days with pairs (2026-12-25 to 28). Every 24 h temperature cell has n of 6–12, below `MIN_PAIRS` of 24, so selection could not switch on for about two weeks. It must start on NWS and say why.

| Source / model | 24 h MAE °C | Bias °C | n |
|---|---|---|---|
| open-meteo / ecmwf_ifs025 | 0.90 | +0.20 | 10 |
| nws / gridpoint (fixed today) | 1.03 | −0.24 | 7 |
| open-meteo / gem_hrdps_continental | 1.57 | −1.57 | 6 |
| open-meteo / gfs_hrrr | 1.68 | −0.98 | 12 |
| open-meteo / best_match | 1.68 | −0.98 | 12 |

- **`best_match` is an alias.** It scores exactly as `gfs_hrrr`: here Open-Meteo resolves its default to HRRR. As a candidate it would only duplicate HRRR under a vaguer name, so it is excluded.
- **Only temperature and rain chance are scored.** Wind, gusts, rain amount, sky and humidity have no score, so they cannot be chosen by skill and stay on NWS. This corrects PRD-0019, which listed wind and rain amount.
- **The rain scores are biased toward wet hours.** A rain pair needs a precipitation report in the observed hour, and dry hours rarely carry one. Over 3 days:
  - KPAE: 26 reports in 318 observations (9 zero, 17 wet)
  - KNUW: 9 in 61 (2 zero, 7 wet)
  - K0S9: 3 in 158 (all wet)
  - C1035 (CWOP): none
  
  So each rain cell is mostly wet hours, n is 0–1, and NWS has no rain row at all, though it carries a PoP on every hour. Rain chance cannot be chosen until dry hours count.
- **Not every model carries every variable.** `gem_hrdps_continental` has no PoP (0 of 795 hours). The others carry temperature, PoP, amount and wind on every hour. NWS is missing wind on 42 of 2,674 hours.
- **The scoring window is 90 days, not 30.** `verification_scores` keys on source, model, lead and metric, not window, so one window is stored. A second, 30-day window would need a second pipeline. 90 days with hysteresis is steadier, and seasonal drift is slow next to a nightly re-score. This corrects PRD-0019's 30 days.
- **The read models take one vintage.** `render()` builds the 48 hours, the 7 days and the summary from one `Vintage`. A blended series is one more `Vintage`-shaped input, so `daily_summary`, `summarise` and frost need no change.

## Recommendation
- **Variables.** Temperature now. Rain chance once dry hours are scored (TASK-0117) and only by Brier skill. Everything else stays on NWS.
- **Candidates.** Every scored source and model except `best_match`.
- **Eligible when:**
  - the 24 h cell has at least 24 pairs and the window has at least 14 days with pairs
  - the candidate's newest vintage was issued within 12 h and covers the next 48 h
  
  Otherwise NWS, and the UI says why ("3 of 14 days scored").
- **Hysteresis.** The choice is stored in a `forecast_selection` table and changes only at the nightly verify. A challenger must beat the incumbent's MAE by at least 0.2 °C, or its Brier by at least 0.01.
- **Bias.** Temperature only. Subtract the selected cell's 24 h bias when it is 0.3 °C or more, capped at ±2 °C, and state it.
- **No unexplained mix.** Each hour is the selected source's value minus the stated bias. Where that source lacks the hour, it is NWS's value, and the count of such hours is published.
- **Reversible.** `hourly.json` and `daily.json` keep the NWS values beside the chosen ones. A per-device Forecast setting, Best or NWS, picks between them in the browser.

## Decision
Graduated into ADR-0035 and Group Y (Milestone 18):
- TASK-0117: dry hours in rain verification
- TASK-0118: the nightly selection
- TASK-0119: the blended read models
- TASK-0120: saying which source each variable uses, and the setting
