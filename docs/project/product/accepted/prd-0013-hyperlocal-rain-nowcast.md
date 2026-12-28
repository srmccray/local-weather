---
id: '0013'
title: Hyperlocal Rain Nowcast
status: Accepted
created: 2026-12-27
target_persona: Wren
component: forecasts
---

# PRD-0013 — Hyperlocal Rain Nowcast

## Who this is for

- **Wren**: deciding whether to step out now or wait 20 minutes for a shower to pass.

## What the person cannot do today

- The finest-grained forecast is hourly. "Rain likely after 2 AM" cannot say "rain starting in 15 minutes, lasting about 30".
- The radar loop shows rain moving, but Wren has to judge its track and speed over Greenbank by eye.

## What good looks like

1. **Next 2 hours.** A strip in the hero or summary: "Light rain starting in about 15 min, easing by 3:40 PM", or "No rain in the next 2 hours".
2. **Honest uncertainty.** The nowcast says when it is unsure (scattered showers, low confidence), and it never contradicts an active warning.
3. **Grounded in data we already pull.** It comes from radar motion or a 15-minute model already behind a provider port, with no new paid service.

## What this does not do

- Minute-by-minute precision claims, or alerts. Push is a separate idea.
- Forecasting beyond 2 hours, which the hourly forecast already covers.

## Checkable Outcomes

1. On recorded radar or model fixtures where rain reaches the town point at a known time, the nowcast's start time is within 10 minutes.
2. On a dry fixture it says "No rain in the next 2 hours". On a fixture with only scattered cells it says showers are possible rather than giving a start time.
3. The hero stays within the performance budget, and no live network is used in tests.

## Linked User Stories

- [`US-0087`: Know whether rain is about to start](../../user_stories/accepted/us-0087-know-whether-rain-is-about-to-start.md)
- [`US-0088`: Get a nowcast that stays current](../../user_stories/accepted/us-0088-get-a-nowcast-that-stays-current.md)
- [`US-0089`: Glance at the next two hours of rain](../../user_stories/accepted/us-0089-glance-at-the-next-two-hours-of-rain.md)

## Candidate Slices (filed on acceptance, 2026-12-27)

SPIKE-0086 graduated these into TASK-0087 to TASK-0089 and ADR-0030. It chose Open-Meteo's native 15-minute CONUS models (RRFS and HRRR), because RainViewer stopped publishing nowcast frames on 2026-01-01. Publishing is split from the domain, so each task stays under 400 lines.

### As proposed

- **SPIKE: pick the nowcast method** (spike): compare (a) Open-Meteo `minutely_15` precipitation (HRRR-backed over the US), (b) motion extrapolation from RainViewer's past radar frames around the town point, and (c) NWS gridpoint data. Score each against recorded cases, then write an ADR.
- **Nowcast domain and read model** (task): a pure `nowcast.py` giving start, end, intensity and confidence for the next 2 h; a `nowcast` block in `now.json`, refreshed at the collector's cadence or faster if the ADR says so; property tests that start comes before end and that dry yields no start.
- **Nowcast strip in the hero** (task): a 2-hour intensity strip with a sentence, a live region on change, motion off under reduced motion, and axe in both themes.
