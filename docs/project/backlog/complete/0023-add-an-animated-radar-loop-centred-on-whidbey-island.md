---
id: 'TASK-0023'
title: "Add an animated radar loop centred on Whidbey Island"
status: Complete
prs: ["#48"]
created: 2026-12-24
target_bc: web
target_release: M5
slice_type: feat
persona: "Wren"
expected_lines: 400
dependencies:
  - TASK-0003
governing_adrs:
  - ADR-0016
  - ADR-0020
governing_prds:
  - PRD-0006
governing_stories:
  - US-0023
mutation_scope:
  - web/src/radar/frames.ts
---

# TASK-0023: Add an animated radar loop centred on Whidbey Island

## Summary
A radar loop over Whidbey Island from RainViewer's past frames, with play/pause, frame times and attribution. It is drawn **without a map library**, so ADR-0016 needs no amendment: decision 3's hand-rolled SVG stands.

**Data source (RainViewer public API, verified 2026-12-25):**
- **Index:** `https://api.rainviewer.com/public/weather-maps.json` (`host` plus `radar.past[]` of `{time, path}`). It holds the last 2 hours at 10-minute steps (13 frames); nowcast is discontinued.
- **Tiles:** `{host}{path}/512/{z}/{x}/{y}/2/1_1.png`, colour scheme 2 (Universal Blue, the only one left), smoothed, no snow.
- **Zoom:** at most 7 since 2026-01-01. At z7 one 512 px tile spans about 2.8° of longitude, so tile (20, 44) covers the whole Whidbey view. The view is that tile cropped to about 47.6–48.6° N and 123.2–121.9° W.
- **CORS:** `Access-Control-Allow-Origin: *` on both the index and the tiles, so the browser fetches them directly. There is no key, nothing goes through our API, and the collector's hourly cadence would be too slow anyway.
- **Terms:** personal and educational use only (this site is a private personal dashboard). Attribution "Weather data by RainViewer", linked to rainviewer.com, is mandatory. The limit is 100 requests per IP per minute; one load is the index plus 13 tiles.

**Web (`web/src/radar/`):**
- `frames.ts` (pure):
  - **Frames:** parses the index into frames sorted by time with duplicates dropped, and builds each frame's tile URL.
  - **Mercator:** lat/lon → pixel within the tile, `tileFor(lat, lon, z)`, and the crop.
  - **Playback:** at 500 ms a frame, holding 1.5 s on the newest.
- `coast.json`: a static coastline for the view. It is generated once by `scripts/build_coastline.py` from a pinned Natural Earth 10 m land release (public domain, SHA-256 checked), clipped and simplified to under 30 kB, and committed. Nothing is fetched at runtime.
- `RadarCard.tsx`:
  - **Layers:** the coastline as SVG, the frame as an `<img>` overlay (`referrerPolicy="no-referrer"`, `alt=""`), KATX and Greenbank town markers, and a scale bar.
  - **Controls:** play/pause and a frame slider. Each frame's time is shown in `HOME_TZ` ("2:40 PM, 20 min ago").
  - **Loading:** frames are preloaded, and the index is refreshed every 10 minutes and on `visibilitychange`.
  - **Reduced motion:** the latest frame is shown paused.
  - **Failure:** "Radar unavailable" when the index fails, with the coastline still drawn.

**Docs:**
- `web-frontend.md`: the external RainViewer origins, and the note that a future CSP must allow them.
- How-to "Use the dashboard": the radar card.
- `README`/attribution: RainViewer.

## Problem Statement & Context
KATX (Camano Island) is a few kilometres away, so local radar coverage is excellent. RainViewer's free tier serves past frames only; NWS/IEM tiles are an alternative.

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0023`](../../user_stories/accepted/us-0023-add-an-animated-radar-loop-centred-on-whidbey-isla.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Radar loop plays recent frames
  Given the recorded RainViewer frame index
  When the user presses play
  Then frames advance oldest to newest with their times shown, and the tile URLs use zoom 7 and the Universal Blue scheme
```

```gherkin
Scenario: Radar respects reduced motion
  Given the OS prefers reduced motion
  When the radar card renders
  Then the latest frame is shown paused
```

```gherkin
Scenario: Radar is credited and private
  Given the radar card has loaded
  Then "Weather data by RainViewer" links to rainviewer.com
  And every radar image is requested without a referrer and for a zoom-7 tile only
```

## Mutation Testing Scope
- Web logic in `web/src/radar/frames.ts`, covered by Vitest boundary tables and seeded generative checks (frame parsing, tile maths, playback timing). Mutmut covers Python only (ADR-0009).
- `scripts/build_coastline.py` is a one-off generator, checked by a test that the committed `coast.json` matches its recorded SHA-256 and bounds.

## Hypothesis Invariant Properties
- (Vitest, seeded) for any frame index, the parsed frames are strictly increasing in time and unique.
- Projecting a lat/lon to a pixel and back recovers the point within half a pixel, and Greenbank always lands inside the crop.

## Scope & Architectural Invariants
- Target: `web` (and the one-off generator script).
- estimated_lines: 400.
- Touched source files stay strictly under 500 lines (ADR-0002).
- No new runtime or dev dependency, so ADR-0016 is unchanged.
- Playwright routes `api.rainviewer.com` and `tilecache.rainviewer.com` to recorded fixtures, so no live network is used in tests (ADR-0020).


- **Why no map library:** RainViewer's zoom-7 cap means the whole view is one tile. A pan/zoom tile map would add a dependency and its supply-chain surface for a view that never pans.
- **Base map:** OpenStreetMap tiles would add a second external origin and a usage policy to follow. A committed public-domain coastline adds neither.
- **Privacy:** the browser requests only a z7 tile, which is regional (about 300 km). The home location is never sent anywhere (ADR-0021).
- **CSP gap:** the site serves no Content-Security-Policy today. If one is added later, it must allow `img-src https://tilecache.rainviewer.com` and `connect-src https://api.rainviewer.com`. That is noted in `web-frontend.md` rather than added here.

## Completion Evidence (2026-12-25)

The radar card loops RainViewer's 13 past frames over the z7 tile (20, 44), using a no-referrer `<img>` and a credential-less, no-referrer index fetch. Playwright serves both RainViewer hosts from fixtures and asserts that every tile URL is zoom 7 and scheme 2 and carries no Referer. The base map is `web/src/radar/coast.json` (10 kB), built by `scripts/build_coastline.py` from Natural Earth 10 m land at commit ca96624 (SHA-256 checked). `tests/test_coastline_properties.py` pins it and checks land and water points around Whidbey. No map library or other dependency was added, so ADR-0016 stands. `web-frontend.md` notes the missing CSP and the two origins it must allow. Deployed from #48 on 2026-12-25 (the deploy job succeeded at f2f4a2a; the bundle in the site bucket contains the tide, marine and radar cards). CI passed pytest, Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
