# ADR-0036: Aurora Watch and Stargazing Window

## Status
Accepted

## Date
2026-12-28

## Context
The Sky card has sun, moon and twilight times, and `hourly.json` has cloud cover, but nothing joins them into "is tonight a good night to look up?" (PRD-0020). [SPIKE-0121](../../backlog/complete/0121-spike-swpc-kp-the-aurora-threshold-and-the-darkness-rules.md) measured the SWPC Kp product, SWPC's own viewing guidance, and USNO sun and moon times for the town point.

## Decision
1. **Kp source.**
   - NOAA SWPC `products/noaa-planetary-k-index-forecast.json`, behind `providers/swpc.py` with a recorded fixture (ADR-0020).
   - It is collected as source `swpc-kp` every 3 hours on the existing hourly schedule, and stored in `kp_forecast` (period start UTC, Kp, kind, scale), owned by `almanac`.
   - The alerts product is not used.
2. **Aurora threshold.**
   - Greenbank is near 53.5° geomagnetic, and the oval's edge sits near 66° − 2·Kp.
   - So a period with `kp ≥ 5.67` (Kp 6−, G2) that overlaps tonight's astronomical night gives "Aurora possible tonight". `kp ≥ 7.67` adds "it may be high in the sky".
   - Below the threshold nothing is shown.
3. **Darkness.**
   - Astronomical night runs from astronomical dusk to dawn (sun 18° below the horizon, `almanac/sun.py`).
   - A night with no astronomical darkness, near the June solstice, has no window.
4. **The moon.**
   - Moonrise and moonset come from Meeus chapter 47's main terms and an altitude search at +0.125°, within 5 minutes of USNO. Either may be absent on a given day.
   - An hour is "dark" when it is inside astronomical night and the moon is below the horizon or under 25 % lit.
5. **Stargazing window.**
   - The longest run of whole dark hours with `sky_cover_pct` under 20, at least 1 hour long, from the published forecast hours (the blend, TASK-0119).
   - The line names the window and the moonset or moonrise that bounds it, or "moon down all night" or "thin moon".
6. **Publication.**
   - `almanac.json` gains `tonight`: `aurora` (`kp_max`, `from`, `to`, `high`) and `stargazing` (`start`, `end`, `moon_note`), each `null` when quiet.
   - It also gains `moonrise` and `moonset` per day.
   - `ingestion` hands `almanac` plain cloud and Kp values (ADR-0014).

## Consequences
- **Quiet most nights.** Both lines are absent most nights, which is the point (PRD-0020 §3).
- **No notifications.** The lines are on the page only.
- **No new dependency, no new browser origin.** The browser reads only `almanac.json`.
- **A small new source.** Three-hourly fetches of a 7 KB file. A failure follows the Group W rules: retry, ledger, catch-up and alarm.
