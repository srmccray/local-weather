---
id: SPIKE-0121
title: 'SPIKE: SWPC Kp, the aurora threshold and the darkness rules'
status: Graduated
prs: ["#105"]
dependencies: []
governing_adrs:
- ADR-0020
- ADR-0014
governing_prds:
- PRD-0020
governing_stories: []
target_bc: almanac
target_release: M19
hypothesis: NOAA SWPC's public Kp forecast, a geomagnetic-latitude threshold, astronomical twilight, moonrise and moonset, and the forecast cloud cover are enough to say "aurora possible tonight" and "clear and dark 11 PM–3 AM" without a new dependency.
timebox: 1d
persona: Wren
slice_type: spike
---

# SPIKE-0121: SWPC Kp, the aurora threshold and the darkness rules

## Hypothesis
NOAA SWPC's public Kp forecast, a geomagnetic-latitude threshold, astronomical twilight, moonrise and moonset, and the forecast cloud cover are enough to say "aurora possible tonight" and "clear and dark 11 PM–3 AM". None of it needs a new dependency.

## Method (timebox 1 day, 2026-12-28)
1. **SWPC data.** Fetched `services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json` and `/products/alerts.json` once, anonymously, with the repo URL as User-Agent.
2. **SWPC guidance.** Read "Tips on Viewing the Aurora", the planetary K-index page and the 3-day geomagnetic forecast page on spaceweather.gov.
3. **USNO reference values.** Fetched sun and moon times from `aa.usno.navy.mil/api/rstt/oneday` for the town point (48.09, −122.58) on seven dates across 2027, to use as test vectors. No precise home coordinates were used (ADR-0021).
4. **The almanac code.** Read `almanac/sun.py`, `almanac/moon.py` and `almanac/sky.py`.

## Findings
- **The Kp product.** It is a JSON list of 3-hour UTC periods (`time_tag` with no offset, `kp` in thirds, `observed` of `observed`, `estimated` or `predicted`, and `noaa_scale`). The sample had 81 rows: 57 observed, 7 estimated and 17 predicted, about 3 days ahead. It is about 7 KB, free and anonymous, and is published by a US government agency.
- **What "Kp 6" means.** SWPC tags **Kp 5.67 (6−) as G2**, the same level as Kp 6. On 2026-12-24 03:00 UTC an observed 5.67 was tagged G2, so "Kp 6 or more" means `kp ≥ 5.67`.
- **Where the oval reaches.** SWPC: the equatorward edge of the oval is "approximately 66 degrees [geomagnetic] at Kp = 0" and "moves equatorward about 2 degrees for each level of Kp". The aurora "can often be observed hundreds of kilometers equatorward". At Kp 6–7 it "might be possible to see the aurora from the northern edge of the United States".
- **Greenbank's geomagnetic latitude.** A centred-dipole estimate (pole near 80.8° N, 72.7° W) gives about **53.5°**. The oval reaches it near Kp 6¼, and the northern horizon is in view from about Kp 5½ to 6.
  - So **Kp ≥ 5.67 after dark** says "Aurora possible, look north".
  - **Kp ≥ 7.67** (8−) adds "it may be high in the sky".
  - Below 5.67 nothing shows (PRD-0020 §3).
- **When to look.** "Best aurora is usually within an hour or two of midnight (between 10 PM and 2 AM local time)." The 3-hour periods that overlap astronomical night are the ones that count.
- **The alerts product.** It is free text (K04/K05/K06 warnings, A20 alerts, summaries) that repeats what the Kp forecast already says. It is left out: the forecast drives the line, and parsing the alerts is a follow-up only if the forecast proves too slow.
- **Darkness.** `almanac/sun.py` has sunrise, sunset and civil twilight but no astronomical twilight (sun 18° below the horizon). Adding it is one `_event` call at zenith 108°. Around the June solstice, at 48° N, the sun only just reaches −18° (USNO 2027-06-21), so a night can have no astronomical darkness. That must read as "no dark window", not as an error.
- **The moon.** `almanac/moon.py` has the phase and the next principal phases, but **no moonrise or moonset**. They need the Moon's position: the main terms of Meeus chapter 47, accurate to about 0.3°, put rise and set within a few minutes. An altitude search with the Moon's standard altitude (+0.125°, refraction and semidiameter less parallax) then finds them.
  - The USNO vectors give a target of 5 minutes.
  - On some days there is no rise or no set (USNO 2027-03-20 and 2027-09-10 have no rise), so either can be `None`.
- **Cloud.** `hourly.json` already has `sky_cover_pct` per hour, from the blend (TASK-0119; NWS for cloud). "Clear" is under 20 %, as in PRD-0020.
- **Where it goes.** The Kp forecast is space weather about the sky, so it belongs to `almanac`, which already holds tides and history. ADR-0014 lets `ingestion` hand plain cloud values to `almanac` (as `planner_context` does), so no context boundary moves. The lines join `almanac.json`, which the Sky card already reads.

## Recommendation
- **Collect.** `providers/swpc.py` adapter, recorded fixture, `almanac/kp_store.py`, migration 0016, and a `swpc-kp` source with a **3 h** cadence on the existing hourly schedule.
- **Moon times.** Moonrise and moonset in `almanac/moon.py` (pure), within 5 minutes of USNO, shown in the Sky card as well.
- **Tonight.** `almanac/night_sky.py` (pure):
  - Astronomical night is astronomical dusk to dawn.
  - "Dark" means night with the moon down or under 25 % lit.
  - The window is the longest run of whole dark hours under 20 % cloud, at least 1 hour long.
  - The aurora watch is the highest Kp in a period that overlaps tonight's night, at least 5.67.
  - Published as `almanac.json` `tonight`, with `aurora` and `stargazing` each `null` when quiet.
- **Show.** At most two lines in the Sky card:
  - "Aurora possible tonight: Kp 6 forecast after 10 PM. Look north."
  - "Clear and dark 11 PM–3 AM; moon sets 12:40 AM."

## Decision
Graduated into ADR-0036 and Group Z (Milestone 19):
- TASK-0122: collect the Kp forecast
- TASK-0123: moonrise, moonset and astronomical twilight
- TASK-0124: tonight's dark, clear window and the aurora watch
- TASK-0125: aurora and stargazing in the Sky card
