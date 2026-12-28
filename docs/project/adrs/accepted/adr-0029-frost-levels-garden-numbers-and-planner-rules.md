# ADR-0029: Frost Levels, Garden Numbers and Planner Rules

## Status
Accepted

## Date
2026-12-27

## Context
PRD-0012 asks for three things: whether tonight will frost, the growing season so far, and the next good window for an outdoor job. [SPIKE-0080](../../backlog/complete/0080-spike-choose-frost-rules-garden-sources-and-planner-rules.md) checked the NWS frost bands, the data already held and the Open-Meteo soil variables. ADR-0014 keeps `forecasts` from importing `almanac`. ADR-0021 keeps every provider request at the town point.

## Decision
1. **Frost levels.** For tonight (local 18:00 to 10:00), from the hourly forecast at the town point, using the night's lowest temperature T:
   - **killing:** T ≤ 24 °F (−4.4 °C)
   - **hard:** T ≤ 28 °F (−2.2 °C)
   - **light:** T ≤ 32 °F, or T ≤ 36 °F (2.2 °C) in an hour that is clear (sky cover ≤ 30 %) and calm (wind ≤ 2.2 m/s, 5 mph)
   - otherwise **none**

   The level starts at the first hour meeting its condition. Dew point at or below 0 °C words it as a white frost; above, as a freeze without visible frost. It applies all year.
2. **Growing degree days.** Base 50 °F, modified method:
   - the maximum is capped at 86 °F, and both values are floored at 50 °F
   - GDD = (max + min) / 2 − 50, summed from January 1
   - the source is the merged daily history behind `history.json`
   - the normal applies the same formula to the 1991–2020 daily normals
3. **Chill hours.** Hours at or below 45 °F since the latest November 1:
   - the source is ERA5 hourly at the town point
   - hours past ERA5's lag come from the latest Open-Meteo vintage, flagged `estimated`
   - there is no normal
4. **Soil temperature.** Open-Meteo hourly `soil_temperature_6cm` at the town point, stored with the forecast hours. There is no normal.
5. **Planner rules are data.** Each activity is a list of per-hour predicates, plus a minimum length and context rules:

   | Activity | Every hour | Context | Minimum |
   |---|---|---|---|
   | Mowing | dry (PoP < 20 %, no precipitation), daylight | no hour ≥ 0.25 mm in the 24 h before | 2 h |
   | Painting | dry, 10–32 °C, humidity < 85 %, daylight | — | 4 h |
   | Kayaking | wind ≤ 4.5 m/s, gust ≤ 6.7 m/s, daylight | rising tide, no small craft advisory in PZZ133/PZZ134 | 2 h |

   The pure planner takes the hours, tides, daylight spans and advisory spans as plain values. A window is a maximal run of hours satisfying every rule.

## Consequences
- **No new provider.** It adds one hourly variable and one nullable column on forecast hours.
- **Frost can show in winter.** The card says so on every night it applies, unlike NWS products, which stop in October.
- **Estimated chill hours.** Hours from forecasts are labelled, so the total can shift a little once ERA5 catches up.
- **Rules change in one place.** Rule changes are edits to one data table, and the property tests check every window against the table.
