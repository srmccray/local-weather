---
id: '0012'
title: Garden and Outdoor Planning
status: Idea
created: 2026-12-27
target_persona: Wren
component: forecasts
---

# PRD-0012 — Garden and Outdoor Planning

## Who this is for

- **Wren**: gardens in Greenbank and plans outdoor jobs (mowing, painting, a kayak on the sound) around the weather.

## What the person cannot do today

- **Frost.** Nothing says whether tonight is frost risk. Wren has to read the low and guess how clear and calm the night will be.
- **Growing season.** There is no measure of the season so far: growing degree days, chill hours, or soil temperature for planting.
- **Planning.** Finding a dry, calm window for a job means scanning the 48-hour chart by eye.

## What good looks like

1. **Frost tonight.** "Frost likely after 2 AM (low 31°F, clear and calm)" appears when it matters, from the forecast low, dew point, sky cover and wind, with a light, hard or killing frost level.
2. **The season so far.** Growing degree days since Jan 1 (base 50°F), chill hours since Nov 1, and 6 cm soil temperature, each against normal where a normal exists.
3. **"Good day for…".** A small planner finds the next windows that fit an activity: mowing (dry for 24 h before), painting (dry, 10–32°C, humidity under 85%), or kayaking (light wind, no small craft advisory, a rising tide in daylight).

## What this does not do

- Plant-specific advice, or any planting calendar beyond the numbers.
- Notifications. That would be a later push-alert PRD.

## Checkable Outcomes

1. On a fixture night with a 30°F low, 10% cover and 1 m/s wind, the card says "Frost likely" with the time it starts. On a cloudy 33°F night it does not.
2. Growing degree days for a recorded year match a hand calculation from `history.json` to within 1 degree day.
3. Each planner window satisfies every rule of its activity for every hour inside it. This is a property test.

## Linked User Stories

- None yet; stories are written when this PRD is accepted.

## Candidate Slices (filed into the backlog when this PRD is accepted)

- **Frost risk tonight** (task): a pure `frost.py` from hourly temperature, dew point, cover and wind, with light, hard and killing levels; a `frost` block in `now.json`; a hero or summary clause. BDD scenarios for clear-and-calm against cloudy-or-breezy nights.
- **Season-to-date garden numbers** (task): GDD base 50°F and chill hours from history, plus Open-Meteo soil temperature behind the existing provider port with a recorded fixture; a Garden card with normals where they exist.
- **"Good day for…" planner** (task): pure window-finding over `hourly.json` and `tides.json`, with activity rules as data. An outlook strip or sheet section lists the next window per activity.
- **SPIKE: choose frost and soil sources and thresholds** (spike): confirm frost rules of thumb for the maritime Northwest and the Open-Meteo soil variables, then write an ADR for the thresholds.
