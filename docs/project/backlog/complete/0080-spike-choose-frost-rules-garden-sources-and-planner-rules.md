---
id: SPIKE-0080
title: 'SPIKE: Choose the frost rules, garden sources and planner rules'
status: Graduated
prs: ["#79"]
dependencies: []
governing_adrs:
- ADR-0014
- ADR-0020
- ADR-0021
governing_prds:
- PRD-0012
governing_stories: []
target_bc: forecasts
target_release: M11
hypothesis: Forecast hourly temperature, sky cover and wind at the town point, plus the history and normals already stored, are enough to call frost tonight, total the growing season and find outdoor windows, with one new hourly variable (6 cm soil temperature) and no new provider.
timebox: 1d
persona: Wren
slice_type: spike
---

# SPIKE-0080: Choose the frost rules, garden sources and planner rules

## Hypothesis
Forecast hourly temperature, sky cover and wind at the town point, plus the history and normals already stored, are enough to:
- call frost tonight
- total the growing season
- find outdoor windows

It needs one new hourly variable (6 cm soil temperature) and no new provider.

## Method (timebox 1 day, 2026-12-27)
1. **Frost and freeze.** Read the NWS criteria for the Pacific Northwest. NWS Portland publishes its partner hazard thresholds; NWS Seattle's own products use the same bands.
2. **Inputs already held.** Check what the read models and stores carry:
   - `hourly.json`: temperature, dew point, humidity, wind, gust, PoP, precipitation and sky cover
   - `history.json`: daily history and its coverage
   - the 1991–2020 daily normals
   - `tides.json` extremes
   - marine alerts for PZZ133 and PZZ134
   - the sun module
3. **Soil temperature.** Find the Open-Meteo variables.
4. **Garden measures.** Choose the growing degree day method and the chill hour model.
5. **Planner rules.** Set the activity rules from the PRD's bounds, and choose what counts as "dry", "light wind" and "rising".

## Findings: frost
- **The NWS bands** (NWS Portland hazard thresholds, which cover western Washington's neighbouring offices with the same wording):
  - **Frost advisory:** minimum shelter temperatures mainly 33–36 °F on nights with good radiational cooling (light winds and clear skies). Issued in the growing season only (April to October).
  - **Freeze:** minimum shelter temperatures of 32 °F or below.
  - **Hard freeze:** 28 °F or below.
- **The classic levels.** Agricultural usage puts a light freeze at 29–32 °F, a moderate or hard freeze at 25–28 °F, and a severe or killing freeze at 24 °F or below. The PRD's light, hard and killing levels map onto these.
- **Shelter versus ground.** The 33–36 °F band exists because grass and leaves on a clear, calm night cool several degrees below the 2 m shelter temperature. On a cloudy or breezy night the same low gives no frost. This is why the PRD's checkable outcome separates the clear, calm 30 °F night from the cloudy 33 °F night.
- **Dew point.** It decides whether frost is visible (a white hoar frost) or a "black" freeze with no deposit. It does not change the risk to plants, so it shapes the wording only.
- **Growing season.** NWS issues frost products April to October only. Greenbank gardeners grow winter crops, so the card shows frost every night it applies, all year.
- **Inputs.** NWS hourly sky cover and wind, at the town point, are already in `hourly.json`. No new source is needed.

## Findings: the season so far
- **Growing degree days (base 50 °F).** The modified method (the one used for corn and most vegetables) caps the daily maximum at 86 °F and floors both maximum and minimum at 50 °F. Then GDD = (max + min) / 2 − 50.
  - Since January 1, from the same merged daily history `history.json` uses: ERA5 at the town point, with observed or partial days per TASK-0050.
  - The normal-to-date applies the same formula to the 1991–2020 daily normals. That makes "ahead or behind normal" a like-for-like comparison.
- **Chill hours.** The 0–45 °F model counts hours with temperature at or below 45 °F (7.2 °C). It is simple, widely published by extension services, and needs hourly data.
  - ERA5 hourly `temperature_2m` at the town point is already fetched by the history adapter (`ERA5_HOURLY`). It lags about 5 days, so the newest hours come from the latest stored Open-Meteo vintage's short-lead hours. They are labelled estimated.
  - There is no published chill-hour normal for Greenbank, so the card shows none (the PRD's "where a normal exists").
- **Soil temperature.** The Open-Meteo forecast API offers hourly `soil_temperature_0cm`, `_6cm`, `_18cm` and `_54cm` in °C. It has no daily soil variable. `soil_temperature_6cm` joins the existing hourly request at the town point, and the card shows the current value and the next 7 days' daily mean computed from the hours. It has no normal.

## Findings: the planner
- **"Dry".** PoP below 20 % and no forecast precipitation in the hour. For mowing, also no hour of 0.25 mm or more in the 24 hours before the window, counting observed rollups for past hours and the forecast for future ones. 0.25 mm is the threshold verification already uses (`WET_MM`).
- **"Light wind" for a kayak.** Sustained wind 4.5 m/s (10 mph) or less and gusts 6.7 m/s (15 mph) or less. No small craft advisory may be active in PZZ133 or PZZ134 for any hour of the window.
- **"Rising tide".** Between a low and the next high in `tides.json`.
- **Daylight.** Between sunrise and sunset at the town point, from `almanac/sun.py`.
- **Minimum lengths.** Mowing 2 h, painting 4 h, kayaking 2 h. A shorter run of good hours is not a window.
- **The bounded-context rule.** `forecasts` may not import `almanac` (ADR-0014). The pure planner takes tides and daylight as plain spans, the way `forecasts/summary.py` takes `TideMark`.

## Decision
Graduated into [ADR-0029](../../adrs/accepted/adr-0029-frost-levels-garden-numbers-and-planner-rules.md), and into TASK-0081 to TASK-0085 (Group R):

| Slice | What | Task |
|---|---|---|
| R1 | Frost risk tonight: pure `forecasts/frost.py`, a `frost` block in `now.json`, a summary clause | TASK-0081 |
| R2 | Growing degree days and chill hours to date: pure `almanac/garden.py`, `garden.json` | TASK-0082 |
| R3 | 6 cm soil temperature from Open-Meteo, and the Garden card | TASK-0083 |
| R4 | "Good day for…" windows: pure `forecasts/planner.py` with rules as data, `planner.json` | TASK-0084 |
| R5 | The planner in the outlook | TASK-0085 |

## Sources
- NWS Portland, [Hazard thresholds for partners](https://www.weather.gov/media/pqr/hazard-thresholds-partner.pdf): Frost Advisory, Freeze Watch and Freeze Warning, with Hard Freeze at 28 °F or below.
- Open-Meteo, [Weather Forecast API](https://open-meteo.com/en/docs): hourly soil temperature at 0, 6, 18 and 54 cm.
