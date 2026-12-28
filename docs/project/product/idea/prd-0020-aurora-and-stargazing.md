---
id: '0020'
title: Aurora and Stargazing
status: Idea
created: 2026-12-28
target_persona: Wren
component: almanac
---

# PRD-0020 — Aurora and Stargazing

## Who this is for

- **Wren**: wants to know when it is worth going outside after dark to look north, or up.

## What the person cannot do today

- The Sky card has sun, moon and twilight times, and the hourly forecast has cloud cover, but nothing joins them into "is tonight a good night to look up?". Aurora reaches northern Puget Sound a few times a year at high Kp, and nothing on the site watches for it.

## What good looks like

1. **Aurora watch.** NOAA SWPC's planetary Kp 3-day forecast (free, public JSON) and active space-weather alerts. At Greenbank's latitude, a forecast Kp of 6 or more after dark is worth a line: "Aurora possible tonight, Kp 6 forecast after 10 PM; look north".
2. **Stargazing line.** Tonight's darkest clear window: astronomical darkness, cloud cover under 20 %, and the moon's phase and set time. For example, "Clear and dark 11 PM–3 AM; moon sets 12:40 AM".
3. **Quiet by default.** Nothing shows when it is cloudy or Kp is low. There are no notifications yet, so this is on the page only.

## What this does not do

- Aurora photography advice or cloud imagery.
- A light-pollution map.

## Checkable Outcomes

1. With a fixture Kp forecast of 6.33 after dusk and clear skies, the Sky card shows the aurora line; with Kp 4 it does not.
2. With 10 % cloud from 23:00 to 03:00 and a new moon, the stargazing line gives that window; with 80 % cloud, nothing shows.
3. The SWPC provider sits behind a port with a recorded fixture (ADR-0020), and runs at most every 3 hours.

## Linked User Stories

- None yet; stories are written when this PRD is accepted.

## Candidate Slices (filed into the backlog when this PRD is accepted)

- **SPIKE: SWPC data, the Kp threshold for 48° N, and the darkness rules** (spike): the endpoints and their terms, the viewing latitude by Kp, and an ADR.
- **Collect the Kp forecast** (task): the provider, the fixture and the schedule.
- **Find tonight's dark, clear window** (task): a pure almanac function, property-tested.
- **Show aurora and stargazing in the Sky card** (task).
