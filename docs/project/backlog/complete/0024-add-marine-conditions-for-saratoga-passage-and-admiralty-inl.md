---
id: 'TASK-0024'
title: "Add marine conditions for Saratoga Passage and Admiralty Inlet"
status: Complete
prs: ["#48"]
created: 2026-12-24
target_bc: forecasts
target_release: M5
slice_type: feat
persona: "Wren"
expected_lines: 430
dependencies:
  - TASK-0012
governing_adrs:
  - ADR-0020
  - ADR-0023
governing_prds:
  - PRD-0006
governing_stories:
  - US-0024
mutation_scope:
  - src/forecasts/marine.py
---

# TASK-0024: Add marine conditions for Saratoga Passage and Admiralty Inlet

## Summary
Marine conditions for the two waters beside Greenbank: Saratoga Passage and Holmes Harbor to the east are in **PZZ133** (Northern Inland Waters Including The San Juan Islands), and Admiralty Inlet to the west is **PZZ134**. Both were checked by point-in-polygon against the NWS zone geometry on 2026-12-25.

**Providers (`providers`, behind ports with recorded fixtures):**
- `NwsAdapter.marine_forecast(zone)`: `GET /zones/forecast/{zone}/forecast`. It returns `properties.updated` and `periods`, each with `number`, `name` and `detailedForecast`, for example "SE wind 10 to 15 kt, becoming E 15 to 25 kt after midnight. Waves around 2 ft or less. A slight chance of rain late."
- `OpenMeteoMarineAdapter`: `marine-api.open-meteo.com/v1/marine` at the town point, for 2 days of hourly `wave_height`, `wave_period`, `wave_direction` and `sea_surface_temperature`. The API snaps the town point to the 48.125, -122.542 sea cell in Saratoga Passage.

**Domain (`src/forecasts/marine.py`, pure):**
- `parse_zone(payload)` returns `MarinePeriod(number, name, text)` for every period, in order.
- `wind(text)` reads the first wind clause into `direction`, `min_kt`, `max_kt` and `gust_kt`. It handles "SE wind 10 to 15 kt", "W wind 5 kt or less", "variable", "rising to", "gusts to 30 kt" and "becoming".
- `waves(text)` reads the wave clause into `min_ft` and `max_ft` ("Waves around 2 ft or less", "Waves 2 to 4 ft", "Seas 3 ft").
- Values are kept in knots and feet as written. SI conversions (m/s, m) are added alongside, in line with the SI-in rule (ADR-0022).

**Storage and collection:**
- `marine_periods` (zone, number, name, text, issued_at) is replaced per zone on each fetch.
- `marine_hours` (time, wave_height_m, wave_period_s, wave_dir_deg, sst_c) is keyed by time; each run overwrites its hours.
- Migration `0009` creates both.
- New sources `nws-marine` (3 h, stale after 9 h) and `open-meteo-marine` (3 h / 9 h), with the usual ledger, freshness and archive.

**API and read model:**
- Owner-only `GET /api/v1/marine` returns `zones` (zone id, name, `issued_at`, periods with `text`, `wind` and `waves`), `hours` (the next 24 h of model waves and SST, labelled `model`), and `alerts`: active alerts whose zones include PZZ133 or PZZ134.
- `marine.json` has the same shape and is published with the other read models.

**Web:**
- `MarineCard.tsx` shows the next period for each zone (wind as "SE 10–15 kt", waves as "2 ft or less", the full text in a `<details>`).
- It also shows the model's wave height now and the next 24 h as a sparkline, and the sea-surface temperature. Both are labelled "Model; not for navigation", as Open-Meteo itself warns.
- The headline of any active marine alert (Small Craft Advisory, Gale Warning) is shown.

**Docs:** `providers.md`, `collector.md` (`marine.json`, the new sources), `api-endpoints.md`, `observation-store.md`.

## Problem Statement & Context
Useful for boating, beach walks and storm watching; small-craft advisories come through the alert feed (TASK-0013).

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0024`](../../user_stories/accepted/us-0024-add-marine-conditions-for-saratoga-passage-and-adm.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Marine card shows the zone forecast
  Given recorded `PZZ133` and `PZZ134` zone forecasts
  When a client calls `GET /api/v1/marine`
  Then each zone has its periods in order with the text, the parsed wind and waves, and the zone name
```

```gherkin
Scenario: Small-craft advisory surfaces on the card
  Given an active Small Craft Advisory for PZZ133 in the alert feed
  When the marine card renders
  Then the advisory headline is shown
```

```gherkin
Scenario: Model waves are labelled as a model
  Given the recorded Open-Meteo marine response
  When the marine read model is published
  Then `marine.json` has 24 upcoming hours of wave height and sea temperature marked `model`
```

```gherkin
Scenario: A failed zone fetch keeps the other zone
  Given PZZ134 answers 500
  When `nws-marine` runs
  Then the run is partial and PZZ133's forecast is stored
```

## Mutation Testing Scope
- `src/forecasts/marine.py` at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Parsing never drops a period: for any well-formed zone payload, the parsed periods equal the payload's numbers and names, in order.
- `wind`: `min_kt <= max_kt <= gust_kt` when present, and its m/s values equal the knots times 0.514444.
- `wind` and `waves` never raise for any text; they return `None` when no clause matches.

## Scope & Architectural Invariants
- Target bounded context: `forecasts` (parsing and store), with the adapters in `providers`, collection in `ingestion`, the route in `composition` and the card in `web`.
- estimated_lines: 430.
- Touched source files stay strictly under 500 lines (ADR-0002).
- Calls go only to the public zone ids and to the town point (ADR-0021). No new dependency.


- **Zones (verified 2026-12-25):**
  - `api.weather.gov/zones/marine/PZZ133` and `PZZ134` return polygons. Points mid-channel in Saratoga Passage, off Camano Head, and in Holmes Harbor fall in PZZ133; a point off Bush Point falls in PZZ134. PZZ135 (Puget Sound and Hood Canal) contains none of them.
  - The alert feed already includes both zones (`NwsArea.alert_zones`, TASK-0013).
- **Zone text:** `GET /zones/forecast/PZZ133/forecast` returns GeoJSON with `properties.updated` and 11 periods of `number`, `name` and `detailedForecast`. The response is about 1.2 MB because of the polygon, so only `properties` is archived.
- **Open-Meteo Marine:**
  - The town point and a Saratoga Passage point both snap to the 48.125, -122.542 cell and return full, non-null hours.
  - Waves come from MeteoFrance MFWAM, ECMWF WAM and GFS Wave; SST comes from MeteoFrance (0.08°).
  - The docs warn that "accuracy at coastal areas is limited" and that it is not for navigation, so the card says so.

## Completion Evidence (2026-12-25)

Migration `0009` ran on deploy: prod `alembic_version` is `0009`. The first prod run stored 22 `marine_periods` (11 each for PZZ133 and PZZ134, issued 2026-12-25 20:48Z) and 48 `marine_hours`. Prod `marine.json` has both zones (Tonight: SE 10-15 kt and SE 15-20 kt, waves 2 ft or less), 24 model hours from 22:00Z (0.44 m, SST 9.3 C, all `model`), both sources `fresh`, and two live Gale Warnings for the zones. Deviation: the zone text is fetched as JSON-LD (about 270 KB, with the polygon as WKT) instead of 1.2 MB of GeoJSON, and the whole response is archived. Mutation: `forecasts.marine` 92%. Deployed from #48 on 2026-12-25 (the deploy job succeeded at f2f4a2a; the bundle in the site bucket contains the tide, marine and radar cards). CI passed pytest, Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
