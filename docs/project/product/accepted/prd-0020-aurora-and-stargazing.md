---
id: '0020'
title: Aurora and Stargazing
status: Accepted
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

- [`US-0122`](../../user_stories/accepted/us-0122-have-the-kp-forecast-collected.md): Have the Kp forecast collected
- [`US-0123`](../../user_stories/accepted/us-0123-know-when-the-moon-is-up.md): Know when the moon is up
- [`US-0124`](../../user_stories/accepted/us-0124-find-tonights-dark-clear-window.md): Find tonight's dark, clear window
- [`US-0125`](../../user_stories/accepted/us-0125-see-tonights-sky-at-a-glance.md): See tonight's sky at a glance

## Refinement notes (SPIKE-0121, 2026-12-28)

- **"Kp 6" means `kp ≥ 5.67`.** SWPC tags 6− as G2, the same level as Kp 6.
- **SWPC alerts are not used.** The Kp forecast carries the same signal.
- **New almanac work.** The almanac needed moonrise, moonset and astronomical twilight, so they are a slice of their own.

## Slices (filed 2026-12-28 as Group Z, Milestone 19)

- **[SPIKE-0121](../../backlog/complete/0121-spike-swpc-kp-the-aurora-threshold-and-the-darkness-rules.md): SWPC data, the Kp threshold for 48° N, and the darkness rules** (spike, graduated into ADR-0036).
- **[TASK-0122](../../backlog/complete/0122-collect-the-kp-forecast.md): collect the Kp forecast** (task): the provider, the fixture and the schedule.
- **[TASK-0123](../../backlog/complete/0123-compute-moonrise-moonset-and-astronomical-twilight.md): compute moonrise, moonset and astronomical twilight** (task).
- **[TASK-0124](../../backlog/complete/0124-find-tonights-dark-clear-window-and-aurora-watch.md): find tonight's dark, clear window and the aurora watch** (task): a pure almanac function, property-tested.
- **[TASK-0125](../../backlog/complete/0125-show-aurora-and-stargazing-in-the-sky-card.md): show aurora and stargazing in the Sky card** (task).
