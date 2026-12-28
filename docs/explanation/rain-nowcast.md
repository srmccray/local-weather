# The rain nowcast: the next two hours

The hourly forecast can say "rain likely after 2 AM" but not "rain starting in 15 minutes". The nowcast (PRD-0013) fills that gap. [ADR-0030](../project/adrs/accepted/adr-0030-rain-nowcast-source-and-rules.md) records the rules, and [SPIKE-0086](../project/backlog/complete/0086-spike-choose-the-rain-nowcast-method.md) the research.

## Where it comes from

NOAA runs two 3 km models over the contiguous US that output precipitation every 15 minutes and update every hour: **RRFS** and **HRRR**. HRRR is due to be retired once RRFSv2 is released. Open-Meteo serves both through the same free API as the hourly forecast, under `minutely_15`. One request at the town point asks both for the next 8 slots.

Two things to know about the values:

- **Each value covers the 15 minutes before its time.** The value labelled 15:30 is the rain from 15:15 to 15:30.
- **Snowfall is in centimetres.** 7 cm of snow is 10 mm of water.

## Why not radar?

Extrapolating radar echoes is how many apps nowcast. RainViewer, the free radar behind the radar card, stopped publishing its own nowcast frames on 2026-01-01. Tracking cells ourselves would mean decoding zoom-7 tiles, where a pixel is over a kilometre, with no new dependencies. NWS gridpoint data is hourly, so it can't help either.

## The rules

| Rule | Value |
|---|---|
| A wet slot | 0.1 mm or more in 15 minutes (0.4 mm/h), averaged over the models that report it |
| Light, moderate, heavy | below 2.5 mm/h, below 7.6 mm/h, 7.6 mm/h or more, at the run's peak (AMS bands) |
| Snow | snowfall water is more than half the precipitation in the run |
| High confidence | both models report, agree on wet or dry in at least 7 of 8 slots, and start within one slot of each other |

The nowcast is one of three kinds:

- **dry:** no model shows a wet slot
- **showers:** the wet slots form more than one run, or confidence is low and any model shows rain. No start time is given, because none would be honest.
- **rain:** a start, and an end unless it runs past the 2 hours

With one model (for example after HRRR is retired), confidence is always low, so the nowcast says "showers possible" rather than a time.

## Alerts

While a flood, winter storm, winter weather, snow, ice, freezing rain or blizzard alert is active for Island County (WAZ333 or WAC029), a dry nowcast doesn't say "No rain". It names the alert, so the two never seem to disagree.
