# ADR-0035: Best-Model Forecast Selection

## Status
Accepted

## Date
2026-12-28

## Context
"Who forecasts my house best?" (TASK-0057, TASK-0058) scores every stored source against our observations, but the site always shows NWS gridpoint. On 2026-12-28 only 3 days had pairs. Only temperature and rain chance are scored, and the rain scores count mostly wet hours, because dry hours rarely carry a precipitation report ([SPIKE-0116](../../backlog/complete/0116-spike-choose-a-forecast-source-per-variable-from-the-scores.md)).

## Decision
1. **Selectable variables.**
   - Temperature, by 24 h MAE.
   - Rain chance, by 24 h Brier, once rain verification counts dry hours (TASK-0117).
   - Every other variable stays on NWS gridpoint.
2. **Candidates and eligibility.**
   - Candidates are every scored source and model except Open-Meteo `best_match`, which resolves to another model.
   - A candidate is eligible when its 24 h cell is ranked (at least `MIN_PAIRS` of 24 pairs, and for rain, `MIN_WET` wet hours), the window has at least 14 days with pairs, and its newest vintage was issued within 12 h and covers the next 48 h.
   - With no eligible candidate, NWS is used, with the reason.
3. **Hysteresis.**
   - `forecast_selection` (variable, source, model, bias, chosen_at, reason) holds the choice. Only the nightly `verify` job changes it.
   - A challenger replaces the incumbent only when it beats the incumbent by at least 0.2 °C MAE, or 0.01 Brier.
   - An incumbent that stops being eligible falls back to NWS.
4. **Bias.**
   - Temperature only: subtract the selected cell's 24 h bias when its magnitude is at least 0.3 °C, capped at ±2 °C.
   - The same shift applies at every lead in the 48 hours and the 7 days.
5. **Blending.**
   - `forecasts/blend.py` (pure) builds one `Vintage`-shaped series from the NWS vintage and the selected one. Each hour's temperature is the selected value minus the bias. Where the selected source lacks the hour, it is NWS's value, and those hours are counted.
   - `render()` uses the series for `hourly.json`, `daily.json` and the summary, unchanged otherwise.
6. **Provenance and reversibility.**
   - The read models add `selection` (source, model, bias, reason, filled hours per variable), and keep `temperature_nws_c` (and the days' NWS highs and lows) beside the chosen values.
   - A per-device Forecast setting, **Best** or **NWS**, in the profile menu's Display group, picks between them in the browser.
   - The 48-hour card and the verification card say which source is in use and why.
7. **Window.** The stored 90-day window, not 30 days. There is one scoring pipeline, and hysteresis covers the slower response.

## Consequences
- **Slow start.** Until about mid-January 2027 the site shows NWS and says how many days are scored.
- **No unexplained mix.** A property test checks that every published hour equals the selected value minus the stated bias, or the NWS value.
- **Sticky choices.** Choices change at most nightly, and only by the stated margins.
- **No new model.** No training, no new provider and no new dependency (ADR-0016). The nowcast keeps its own rule (PRD-0013).
