---
id: SPIKE-0086
title: 'SPIKE: Choose the rain nowcast method'
status: Graduated
prs: ["#83"]
dependencies: []
governing_adrs:
- ADR-0016
- ADR-0018
- ADR-0020
- ADR-0021
governing_prds:
- PRD-0013
governing_stories: []
target_bc: forecasts
target_release: M12
hypothesis: A free 15-minute precipitation forecast already behind the Open-Meteo port can say when rain starts and stops over the next 2 hours at the town point, honestly enough to show, with no new provider or dependency.
timebox: 1d
persona: Wren
slice_type: spike
---

# SPIKE-0086: Choose the rain nowcast method

## Hypothesis
A free 15-minute precipitation forecast already behind the Open-Meteo port can say when rain starts and stops over the next 2 hours at the town point. It must be honest enough to show, with no new provider or dependency.

## Method (timebox 1 day, 2026-12-27)
1. **Candidates.** Compare the PRD's three: (a) Open-Meteo `minutely_15` precipitation, (b) motion extrapolation from RainViewer's past radar frames, and (c) NWS gridpoint data.
2. **Probe.** Request `minutely_15` at the town point (48.09, −122.58) for each candidate model, and read the provider documentation for resolution, horizon and update cadence.
3. **Rules.** Choose what counts as wet, how intensity is banded, and when the nowcast must say it is unsure.
4. **Cadence and cost.** Fit the refresh into the existing 15-minute alert-poll pattern without a database write or a CloudFront invalidation per run.

## Findings: the candidates
- **(a) Open-Meteo `minutely_15`.**
  - Native 15-minute precipitation for CONUS comes from NOAA's 3 km models: **RRFS CONUS 15-minutely** (`ncep_rrfs_conus`) and **HRRR CONUS 15-minutely** (`gfs_hrrr`). Both run every hour out to 18 hours. Open-Meteo notes HRRR "will be discontinued … with the release of RRFSv2".
  - Elsewhere, and for other models, Open-Meteo interpolates hourly data to 15 minutes. That is no better than the hourly forecast already held.
  - Probe on 2026-12-28 04:15 UTC: `gfs_hrrr`, `ncep_rrfs_conus` and `ncep_nbm_conus` each returned 12 non-null slots for `forecast_minutely_15=12`; `best_match` also answered. The night was dry, so all values were 0.0.
  - It is the same provider, port and free non-commercial tier as the hourly forecast. One request with two models every 15 minutes adds 96 calls a day.
- **(b) RainViewer motion extrapolation: rejected.**
  - RainViewer discontinued its nowcast (future) frames on 2026-01-01. Only the past 2 hours remain, at 10-minute steps.
  - Tiles are capped at zoom 7, with one colour scheme (Universal Blue). The limit is 100 requests per IP per minute, for personal and educational use only.
  - Extrapolating motion would mean decoding PNG tiles and tracking cells in our own code, with no new dependency (ADR-0016). That is a project of its own, and at zoom 7 a pixel is over a kilometre.
- **(c) NWS gridpoint data: rejected.** Its layers are hourly at best, so it cannot say "starting in 15 minutes".

## Findings: the rules
- **Wet.** A 15-minute slot is wet at 0.1 mm or more (0.4 mm/h), the smallest amount a model reports.
- **Intensity.** It is taken from the peak consensus rate, using the AMS rainfall-rate bands: light below 2.5 mm/h, moderate below 7.6 mm/h, heavy at 7.6 mm/h or more. Snow is worded as snow when snowfall is most of the precipitation.
- **Consensus and confidence.** The consensus rate of a slot is the mean of the models that report it. Confidence is high only when both models report, agree on wet or dry in at least 7 of the 8 slots, and start within 15 minutes of each other. Otherwise it is low.
- **Honest uncertainty.** The nowcast says "Showers possible in the next 2 hours" and gives no start time when either:
  - the wet slots form more than one run
  - confidence is low and any model shows rain
- **Never contradicts a warning.** While a flood, winter storm, snow or ice alert is active for the land zones, a dry nowcast does not say "No rain". It names the alert instead.
- **Scoring.** The PRD's checkable outcome 1 is tested on recorded-shape fixtures with a known start. Every raw payload is archived (ADR-0018), so a later task can score the nowcast against C1035's 5-minute rain once wet cases accumulate.

## Findings: cadence and cost
- **The job.** A new `nowcast` job on its own 15-minute schedule makes one Open-Meteo request, archives the raw payload, computes the nowcast and publishes `nowcast.json` alone. It opens no database connection. The minutely values are not needed in Neon, because the archive holds them.
- **No invalidation.** Read models are served with `public, max-age=60, must-revalidate`, so the job publishes without a CloudFront invalidation. One every 15 minutes would be about 2,900 paths a month, past the 1,000 free.
- **Staleness.** The web hides the strip when `nowcast.json` is more than 45 minutes old.

## Decision
Graduated into [ADR-0030](../../adrs/accepted/adr-0030-rain-nowcast-source-and-rules.md), and into TASK-0087 to TASK-0089 (Group S):

| Slice | What | Task |
|---|---|---|
| S1 | The 2-hour nowcast: pure `forecasts/nowcast.py`, start, end, intensity, confidence and kind | TASK-0087 |
| S2 | The `nowcast` job every 15 minutes, publishing `nowcast.json` | TASK-0088 |
| S3 | The nowcast strip in the hero | TASK-0089 |

## Sources
- Open-Meteo, [Weather Forecast API](https://open-meteo.com/en/docs), the 15-minutely data notes.
- Open-Meteo, [GFS and HRRR API](https://open-meteo.com/en/docs/gfs-api): HRRR and RRFS CONUS 15-minutely, 18 h, updated every hour.
- RainViewer, [Weather Maps API](https://www.rainviewer.com/api/weather-maps-api.html) and [transition FAQ](https://www.rainviewer.com/api/transition-faq.html): nowcast discontinued on 2026-01-01.
