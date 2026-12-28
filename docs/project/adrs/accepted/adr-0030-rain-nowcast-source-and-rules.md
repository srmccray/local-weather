# ADR-0030: Rain Nowcast Source and Rules

## Status
Accepted

## Date
2026-12-27

## Context
PRD-0013 asks for the next 2 hours of rain at the town point: when it starts, when it eases, and an honest word when that is unclear. [SPIKE-0086](../../backlog/complete/0086-spike-choose-the-rain-nowcast-method.md) compared Open-Meteo's 15-minute data, RainViewer radar and NWS gridpoints. ADR-0016 forbids new dependencies, ADR-0018 archives every raw payload, ADR-0020 forbids live network in tests and ADR-0021 keeps requests at the town point.

## Decision
1. **Source.** Open-Meteo `minutely_15` `precipitation` and `snowfall` at the town point, from `ncep_rrfs_conus` and `gfs_hrrr` in one request: the next 8 slots (2 hours) from the current 15-minute slot. Both are native 15-minute CONUS models updated hourly. A model that returns no values is left out, so the retirement of HRRR leaves RRFS alone.
2. **Slots.** A slot is wet when its consensus amount (the mean of the reporting models) is 0.1 mm or more. Intensity comes from the peak consensus rate (amount × 4): **light** below 2.5 mm/h, **moderate** below 7.6 mm/h, **heavy** above. It is **snow** when snowfall is more than half the precipitation over the wet slots.
3. **Confidence.** **High** when two models report, they agree on wet or dry in at least 7 of the 8 slots, and their first wet slots are within 15 minutes of each other. Otherwise **low**.
4. **Kind.**
   - **dry:** no model shows a wet slot
   - **showers:** the consensus wet slots form more than one run, or confidence is low and any model shows a wet slot. There is no start time.
   - **rain:** otherwise. The start is the first wet slot ("now" when it is the current one), and the end is the end of that run, or none when it runs past the horizon.
5. **Alerts.** While a land-zone alert (WAZ333 or WAC029) for flood, winter storm, winter weather, snow, ice, freezing rain or blizzard is active, a dry nowcast names the alert instead of saying "No rain".
6. **Job.** A `nowcast` job on its own `rate(15 minutes)` schedule. It fetches, archives the raw payload under `raw/open-meteo-nowcast/`, computes the nowcast and publishes `nowcast.json` alone. It reads alerts from the published `alerts.json` through the sink, opens no database connection and makes no CloudFront invalidation, because read models carry `max-age=60`.
7. **Staleness.** The web hides the strip when `nowcast.json` is more than 45 minutes old.

## Consequences
- Rain timing to 15 minutes for 96 Open-Meteo calls a day, within the free tier, with no new provider or dependency.
- The quality is the 3 km models' quality. Radar extrapolation can return if a provider offers nowcast frames again.
- The minutely values live in the archive only. A later task can score them against C1035's 5-minute rain.
