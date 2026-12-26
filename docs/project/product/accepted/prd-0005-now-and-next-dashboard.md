---
id: '0005'
title: Now and Next Dashboard
status: Accepted
created: 2026-12-24
target_persona: Wren
component: web
---

# PRD-0005 — Now and Next Dashboard

## Who this is for

- **Wren**: a phone-first glance at what it is like outside and what is coming in the next two days.
- **Quinn**: legible, accessible charts with honest freshness and cold-wake states.

## What the person cannot do today

- Checking several apps and NWS pages to piece together conditions for central Whidbey.

## What good looks like

1. A hero with current conditions, provenance and freshness; a 48-hour chart; a 7-day outlook; an alert banner.
2. Installable PWA that shows the last snapshot offline and skeletons during cold wakes.

## What this does not do

- Global location search.
- Ads or third-party trackers.

## Checkable Outcomes

1. Dashboard first meaningful paint < 1.5 s warm and < 4 s on a cold wake on mobile.
2. axe reports 0 serious/critical violations on every view.
3. Active NWS alerts for Island County appear within one collector cycle.

## Linked User Stories

- [`US-0017`: Serve the Now read model and render the current-conditions hero](../../user_stories/accepted/us-0017-serve-the-now-read-model-and-render-the-current-co.md)
- [`US-0018`: Render the next-48-hours chart with temperature, rain and wind](../../user_stories/accepted/us-0018-render-the-next-48-hours-chart-with-temperature-ra.md)
- [`US-0019`: Render the 7-day outlook with NWS narrative and an alert banner](../../user_stories/accepted/us-0019-render-the-7-day-outlook-with-nws-narrative-and-an.md)
- [`US-0020`: Make the dashboard an installable PWA with offline last-known snapshot](../../user_stories/accepted/us-0020-make-the-dashboard-an-installable-pwa-with-offline.md)
- [`US-0055`: Serve the PWA manifest, icons and worker without long-lived caching](../../user_stories/accepted/us-0055-serve-the-pwa-manifest-icons-and-worker-without-lo.md)

## Implementing Backlog Tasks

- [`TASK-0017`: Serve the Now read model and render the current-conditions hero](../../backlog/complete/0017-serve-the-now-read-model-and-render-the-current-conditions-h.md)
- [`TASK-0018`: Render the next-48-hours chart with temperature, rain and wind](../../backlog/complete/0018-render-the-next-48-hours-chart-with-temperature-rain-and-win.md)
- [`TASK-0019`: Render the 7-day outlook with NWS narrative and an alert banner](../../backlog/complete/0019-render-the-7-day-outlook-with-nws-narrative-and-an-alert-ban.md)
- [`TASK-0020`: Make the dashboard an installable PWA with offline last-known snapshot](../../backlog/complete/0020-make-the-dashboard-an-installable-pwa-with-offline-last-know.md)
