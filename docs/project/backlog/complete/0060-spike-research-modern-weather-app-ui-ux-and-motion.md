---
id: SPIKE-0060
title: 'SPIKE: Research modern weather-app UI, UX and motion, and propose a design identity'
status: Graduated
prs: ["#59"]
dependencies: []
governing_adrs:
- ADR-0016
governing_prds:
- PRD-0005
governing_stories: []
target_bc: web
target_release: M9
hypothesis: A place-based identity, a two-tap profile menu, a plain-language summary and a restrained motion system make the phone glance faster and calmer than eleven equal cards, using only Baseline platform features and no new dependencies.
timebox: 1d
persona: Quinn
slice_type: spike
---

# SPIKE-0060: Research modern weather-app UI, UX and motion, and propose a design identity

## Hypothesis
A dashboard with its own place-based identity, a two-tap profile menu for preferences, a plain-language summary and a restrained motion system makes the phone glance faster and calmer than today's stack of eleven equal cards. All of it can be built with Baseline platform features and no new dependencies (ADR-0016).

## Method (timebox 1 day, 2026-12-25)
1. **Audit the shipped UI** with the e2e fixtures: Pixel 7 and desktop Chrome, day and night, at the fold and full page.
2. **Review movie-ranking-v2's design**: `tokens.css`, `motion.css`, `TopNavBar.tsx`. The aim is to borrow its engineering patterns, not its look.
3. **Desk research**:
   - weather-app design commentary
   - meteogram practice
   - WCAG motion guidance
   - current browser support for the platform features this would use

## Findings: today's UI
- **The header crowds the first screen.** On a 412 px-wide phone it takes about 25% of the first screen: US/Metric, System/Day/Night, the service chip, the owner email and **Sign out**. The location title wraps to two lines.
- **The page is long and flat.** The phone page is about 4,580 CSS px tall: the alert, eleven cards and the year calendar, all the same width and weight. There is no way to jump to a section. On desktop a single 1,000 px column leaves most of a wide screen empty.
- **Nothing answers the question in words.** The glance needs "Rain from about 11 PM, gusts to 30 tomorrow morning", but today it is spread across the hero, the 48-hour chart and the 7-day list.
- **The look is generic and unrelated to the place.** It uses neutral cards with one accent blue (`#0b6aa2`). The hero has no condition icon, and the sky (TASK-0022) only switches between day and night.
- **Motion is almost absent.** The radar loop and the skeleton shimmer are the only moving parts. There are no motion tokens, and no reduced-motion policy beyond the radar's.
- **Freshness is loud.** A stale primary station gets a bold amber outlined chip next to "Now", which outranks the temperature it qualifies.
- **What works:** the 48-hour chart, the tide curve, the calendar heatmap and the radar card are good data views. AA contrast holds in both themes, and the PWA and gate states are solid.

## Findings: movie-ranking-v2 (borrow the engineering, not the look)
- **Borrow:**
  - three motion tiers as tokens (`--duration-micro` 150 ms, `--duration-ui` 320 ms, `--duration-chart` 540 ms) with one ease-out curve (`cubic-bezier(0.16, 1, 0.3, 1)`)
  - an exit-presence hook, so popovers and drawers animate out before they unmount
  - a global `prefers-reduced-motion: reduce` policy
  - Playwright waiting for finite animations to settle before axe runs
  - an account pill that opens a popover with a **Theme** segmented control, which is exactly the shape of the requested profile dropdown
- **Don't borrow:**
  - the cinema palette (near-black violet canvas, purple and gold accents)
  - ambient glows, Ken Burns drift and mosaic pans
  - the "Wrapped" celebration choreography

  These suit a film diary, not a calm instrument you check while putting on boots.

## Findings: research
- **Glanceability first.** Commentary agrees the home screen should lead with now, the next hours and the next days, with detail one step in ([Clime](https://climeradar.com/blog/designing-an-intuitive-weather-app-home-screen); [UX Collective](https://uxdesign.cc/design-for-the-user-lessons-from-weather-apps-c4f8d37bcf44); [Canonical](https://ubuntu.com/blog/app-patterns-applied-weather-key-journeys?format=md); [Core77](https://core77.com/posts/109456/Good-and-Bad-Design-in-Weather-Apps)).
- **Say it in words.** Dark Sky's lasting lesson is a generated plain-language summary built from condition tokens ("drizzle starting in 15 minutes"), sitting under a chart that limits precision to what the data supports ([Fast Company](https://fastcompany.com/90830240/the-lessons-apple-weather-should-have-learned-from-dark-sky); [Nightingale](https://nightingaledvs.com/dark-sky-weather-data-viz/); [Dark Sky translations](https://www.github.com/darkskyapp/translations); [The Weather Company](https://www.weathercompany.com/blog/minute-by-minute-forecasting/)).
- **Atmosphere without obfuscation.** Apple Weather's condition- and sun-driven backgrounds make the app feel alive ([TechCrunch](https://techcrunch.com/?p=2162347); [MacRumors](https://macrumors.com/2021/06/07/apple-reveals-redesigned-weather-ios-app)). Critics warn that decoration can hide the data ([Fast Company](https://fastcompany.com/90830240/the-lessons-apple-weather-should-have-learned-from-dark-sky); [Lickability](https://lickability.com/blog/apple-sports/)). So the sky belongs behind the hero only, and it must never cost contrast.
- **Meteogram practice.** Use hourly precipitation bars rather than 3-hour blocks, shade daylight against night, fill under the temperature curve, keep pictograms small so they never overlap the data, and put every variable on one time axis ([meteoblue](https://www.meteoblue.com/en/blog/article/show/40286_Updated+meteograms); [meteoblue multi-model](https://www.meteoblue.com/en/blog/article/show/40341_MultiModel+Meteogram+Improvements); [NWS technical attachment](https://www.weather.gov/media/wrh/online_publications/TAs/ta0113.pdf); [Wikipedia](https://wikipedia.com/wiki/Meteogram)).
- **Motion and accessibility.** WCAG 2.3.3 (AAA) covers motion triggered by interaction, and 2.2.2 covers motion the page starts. The recommended technique is the `prefers-reduced-motion` query, in CSS (C39) and in script (SCR40). The criteria cite vestibular reactions, such as dizziness and nausea, as the reason ([W3C Understanding 2.3.3](https://w3.org/WAI/WCAG21/Understanding/animation-from-interactions); [W3C C39](https://www.w3.org/WAI/WCAG22/Techniques/css/C39.html); [web.dev motion](https://web.dev/learn/accessibility/motion.md); [NHS checklist](https://nhsuk.github.io/accessibility-checklist/pages/2.3.3-animation-respects-reduce-motion-settings)).

## Findings: platform support (progressive enhancement only)
| Feature | Use here | Support found (verify on MDN at build time) |
|---|---|---|
| Popover API + CSS anchor positioning | profile menu | anchor positioning: Chrome/Edge 125, Firefox 147, Safari 26 ([Chrome docs](https://developer.chrome.com/docs/css-ui/anchor-positioning-api?authuser=3); [W3C WD](https://www.w3.org/TR/css-anchor-position/)) |
| Same-document View Transitions | theme and unit switches, section changes | Baseline newly available; Firefox 144, Safari 18.x ([web.dev](https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available.md); [Chrome 2025](https://developer.chrome.com/blog/view-transitions-in-2025)) |
| Scroll-driven animations | section nav progress, gentle reveals | Chrome 115, Safari 26, Firefox 159 ([WebKit](https://www.webkit.org/blog/17101/a-guide-to-scroll-driven-animations-with-just-css/); [InfoQ](https://infoq.com/news/2026/12/firefox-159-scroll-animations)) |
| `light-dark()` + `oklch()` + relative colour | identity tokens | Baseline colour-theme features ([web.dev](https://web.dev/articles/baseline-in-action-color-theme); [Chrome colour guide](https://developer.chrome.com/docs/modern-web-guidance/guides/visual-design/color)) |

Every one degrades to a working static page. None of them needs a dependency.

## Recommendation: an identity of its own, "Tideline"
Build the identity from the place: Saratoga Passage, fog, evergreens, driftwood and a long horizon. It should feel distinct from movie-ranking-v2's night-cinema look.
- **Palette roles** (OKLCH, `light-dark()`):
  - *Sky*: a four-stop band (dawn, day, dusk, night) interpolated from sun altitude
  - *Water*: teal-to-slate, used for tides, marine and rain
  - *Evergreen*: the accent for actions and focus
  - *Driftwood*: warm neutral surfaces
  - *Signal*: amber for advisory, red for warning
  - The existing `--viz-*` data scales stay.
- **Signature motif.** A thin horizon "tideline" runs under the header and the hero, carrying today's tide curve as a hairline. It is the one decorative element that is also data.
- **Type.** The system UI stack, a big tabular-numeral temperature, small caps labels and generous line-height. No web font, so there is no new asset or licence and no layout shift.
- **Motion character.** "Weather moves slowly": soft cross-fades and drifts, never bounces. Three tiers: `--motion-quick` 140 ms (controls), `--motion-settle` 360 ms (panels), `--motion-drift` 900 ms or more (sky and data reveals, once per load).
  - `prefers-reduced-motion: reduce` removes every non-essential transform and opacity change.
  - The radar loop is essential, and it stays user-paused.
- **Layout.**
  - One column on a phone, led by a compact header: the title, a live temperature pill once the hero scrolls away, and the profile avatar.
  - Sections run Now, Coast, Sky, Climate, behind sticky chips.
  - From 900 px wide, the cards flow into a two-column grid sized by container queries.

## Candidate slices
The profile dropdown is filed now as Proposed TASK-0061 under PRD-0005, because it was asked for directly and can go first. The others are PRD-0011's candidate slices C1 to C12, specified below and filed as tasks when PRD-0011 is accepted. The task guard only allows tasks under accepted PRDs.

| Slice | Slice |
|---|---|
| TASK-0061 (filed) | Move theme, units and service status into a profile dropdown |
| C1 | Tideline identity tokens, type scale and motion tokens (drafts ADR-0027) |
| C2 | Living-sky hero background from sun altitude and conditions |
| C3 | Plain-language "today in a sentence" summary |
| C4 | Sections, sticky section nav and a two-column desktop grid |
| C5 | Meteogram upgrade for the next 48 hours, with scrubbing |
| C6 | A hand-drawn SVG condition icon set with day and night variants |
| C7 | Apply the motion system: reveals, chart draw-on, number tweens, view transitions |
| C8 | Sun-arc and moon-phase visual for the sky card |
| C9 | Day detail sheet from the 7-day outlook |
| C10 | Calmer freshness and severity-styled alerts |
| C11 | Accessibility pass: forced colours, 200% zoom, chart data tables |
| C12 | Front-end performance budget in CI |

## Risks
- **The sky background could hurt contrast.** Hero text sits on a scrim, and both the gradient endpoints are checked by axe.
- **Motion could look cheap or cause discomfort.** Reduced-motion is tested in e2e, through `document.getAnimations()` being empty after load.
- **Scope creep.** Each slice is under 400 lines. The identity tokens land first, so later slices only consume them.

## Candidate slice specifications (PRD-0011)

Each slice is under 400 lines, adds no dependencies, and is tested with reduced motion on and off. When PRD-0011 is accepted, each becomes a task with this summary and these scenarios.

### C1: Tideline identity tokens, type scale and motion tokens
*About 320 lines. Depends on: none.*

The design foundation every later slice consumes, recorded in ADR-0027 ("Tideline visual identity and motion system").
- **Tokens.** `tokens.css` moves to OKLCH, using `light-dark()` where the theme only flips lightness, and keeps today's semantic names working.
  - New roles: `--sky-*` (the dawn, day, dusk and night stops), `--water-*`, `--evergreen-*` (the accent and focus), `--driftwood-*` (surfaces) and `--signal-*`.
  - `--viz-*` is kept.
  - Every text and surface pair is checked by a contrast test that reads the token file, at AA in both themes.
- **Type scale.** Tokens for the display, title, body and caption sizes, with `font-variant-numeric: tabular-nums` as the default for data.
- **Motion tokens and policy (`styles/motion.css`):**
  - tiers `--motion-quick` (140 ms), `--motion-settle` (360 ms) and `--motion-drift` (900 ms)
  - one ease, `--ease-weather: cubic-bezier(0.2, 0.7, 0.2, 1)`
  - a global reduced-motion rule
  - a `useReducedMotion()` hook for script-driven motion
- **Tideline motif.** A reusable `<Tideline/>` hairline drawing today's tide curve under the header, from `tides.json`. It is decorative and `aria-hidden`, with the data still in the Tides card.

```gherkin
Scenario: Every token pair meets AA
  Given the day and night token sets
  When the contrast test runs
  Then every declared text and surface pair is at least 4.5:1 and every large or graphic pair at least 3:1
```

```gherkin
Scenario: Reduced motion is global
  Given prefers-reduced-motion is reduce
  When the dashboard loads
  Then document.getAnimations() is empty after 1 second
```

- ADR-0027 is drafted in this slice.

### C2: Living-sky hero background from sun altitude and conditions
*About 280 lines. Depends on: C1.*

The hero sits on a sky gradient computed, not painted:
- **Sun altitude.** It comes from `almanac.json`'s solar times, interpolated across the dawn, day, dusk and night stops. A pure `skyStops(now, sun)` returns two OKLCH stops.
- **Conditions.** `now.json` tints those stops: cloud cover desaturates them, rain cools and darkens them, and fog lifts them toward grey.
- **Change.** The gradient cross-fades over `--motion-drift` when the stops change (an observation or theme change), and is static otherwise.
- **Optional particles.** A light rain or snow layer, a CSS-only repeating gradient that translates slowly. It shows only with `prefers-reduced-motion: no-preference`, only when it is raining or snowing now, and it pauses when the tab is hidden.
- **Contrast.** Text sits on a scrim token, and an e2e test samples both gradient endpoints for each sky state against the hero text.

```gherkin
Scenario: The sky follows the sun
  Given fixtures at dawn, midday, dusk and night
  When the hero renders
  Then its background stops match skyStops for each time and the hero text stays AA
```

```gherkin
Scenario: Rain shows, then stills under reduced motion
  Given it is raining now
  When the hero renders with no motion preference, then with reduce
  Then the rain layer animates in the first case and is absent in the second
```

### C3: Plain-language "today in a sentence" summary
*About 300 lines. Depends on: none.*

A generated headline under the hero temperature, such as "Rain from about 11 PM, heaviest after 2 AM. Gusts to 30 mph tomorrow morning. King tide at 7:48 PM."
- **Domain** (`forecasts/summary.py`, pure): `summarise(hours, alerts, tides, now, zone)` picks at most three clauses by priority:
  - an active warning
  - precipitation onset, end or peak in the next 24 h (≥ 40% PoP or ≥ 0.25 mm/h)
  - wind gusts ≥ 25 mph
  - a temperature swing of ≥ 15 °F, or a freeze
  - a king tide or coastal flood
  - otherwise "Dry and calm through tomorrow."
- Times are rounded to the hour ("about 11 PM"). Each clause comes from a template with unit-neutral numbers, which the web formats in the owner's units.
- **Read model.** `now.json` gains `summary: {clauses: [{kind, at, value}], generated_from}`. The web renders it from a phrase table, so units and the 12/24-hour setting apply.
- **Tests.** BDD from recorded hourly fixtures, plus Hypothesis properties: never more than three clauses, a warning always first, and no clause in the past.

```gherkin
Scenario: Rain onset leads the sentence
  Given hourly fixtures with rain starting at 23:00 and gusts to 30 mph at 08:00
  When the read models publish
  Then the summary reads rain from about 11 PM, then gusts to 30 mph tomorrow morning
```

```gherkin
Scenario: A warning always comes first
  Given an active Gale Warning and rain this evening
  When the read models publish
  Then the first clause is the warning
```

- mutation: `src/forecasts/summary.py` >=80% (ADR-0009).

### C4: Sections, sticky section nav and a two-column desktop grid
*About 300 lines. Depends on: TASK-0061.*

- **Sections.** The cards are grouped under four named sections: **Now** (alerts, hero, 48 hours, 7 days), **Coast** (tides, marine, radar), **Sky** (sun and moon) and **Climate** (normals, water year, the last year). Each is a `<section>` with a heading.
- **Section nav.** A sticky row of chips under the header, which scroll-spies with IntersectionObserver.
  - Progress shows as a hairline, via a scroll-driven animation where supported and a static active state otherwise.
  - Selecting a chip scrolls to its section and moves focus there.
- **Compact header.** Once the hero has scrolled away, the header shows the current temperature and condition as a pill.
- **Desktop.** From 900 px wide, sections lay out in a two-column grid, with wide cards (48 hours, radar, the last year) spanning both columns. Cards size themselves with container queries, not viewport breakpoints.

```gherkin
Scenario: Jump to a section
  Given the dashboard on a phone
  When the owner selects the Coast chip
  Then the Tides card is at the top, the Coast chip is current, and focus is on the Coast heading
```

```gherkin
Scenario: Desktop uses the width
  Given a 1440 px viewport
  When the dashboard renders
  Then Now and Coast cards sit in two columns and the page is under 60% of the single-column height
```

### C5: Meteogram upgrade for the next 48 hours, with scrubbing
*About 380 lines. Depends on: C1.*

The 48-hour chart becomes a proper meteogram, following meteoblue and NWS practice:
- **Daylight bands.** Day and night are shaded from the almanac.
- **Temperature.** A filled area under the curve, plus a dashed feels-like line.
- **Rain.** Hourly bars coloured by intensity (`--water-*`), with PoP as a thin line on a second axis.
- **Wind.** A row of direction arrows sized by speed, with gust ticks.
- **Now marker.** A vertical line at the current hour.
- **Scrubbing.** Pointer drag or arrow keys move a crosshair, and a readout (time, temperature, rain, wind) updates in a live region at a polite rate.
- **Data table.** It stays available ("Show as table").

Everything is still hand-made SVG (ADR-0016).

```gherkin
Scenario: Scrub the forecast by keyboard
  Given the meteogram has focus
  When the owner presses the right arrow six times
  Then the readout shows the forecast six hours ahead
```

```gherkin
Scenario: Night is shaded
  Given fixtures spanning dusk and dawn
  When the meteogram renders
  Then the shaded band runs from civil dusk to civil dawn
```

### C6: A hand-drawn SVG condition icon set with day and night variants
*About 260 lines. Depends on: C1.*

A small, consistent icon set, hand-made SVG with a 24 px grid and a 1.75 px stroke drawn in `currentColor`:
- **Conditions:** clear (sun or moon), partly cloudy (day and night), cloudy, fog, drizzle, rain, heavy rain, showers, thunder, snow, sleet and wind.
- **Mapping.** One `conditionIcon(nwsIconOrCode, isNight)` mapping covers NWS icon URLs and Open-Meteo WMO codes. It is pure and tested on every code in the fixtures.
- **Where.** The icons replace the outlook's emoji or glyphs, and are added to the hero and the meteogram.
- **Motion.** Under no motion preference, the sun's rays turn slowly and rain falls in a three-frame loop over `--motion-drift`. Under reduce, they are static.

```gherkin
Scenario: Every condition has an icon
  Given every NWS icon and WMO code in the fixtures
  When conditionIcon maps them for day and night
  Then each maps to a named icon and none falls back to unknown
```

### C7: Apply the motion system: reveals, chart draw-on, number tweens and view transitions
*About 320 lines. Depends on: C1, C4.*

Motion that explains change, once, and never loops for decoration:
- **Card reveals.** Sections fade and rise 8 px as they first enter the viewport, staggered 40 ms within a section. This uses a scroll-driven `view()` timeline where supported, and IntersectionObserver otherwise.
- **Chart draw-on.** Lines draw with `stroke-dashoffset` over `--motion-settle`, and bars grow from the baseline, on first view only.
- **Number tweens.** When a refreshed read model changes the temperature or a value, it counts to the new value over 360 ms (`requestAnimationFrame`). Screen readers get only the final value.
- **View transitions.** Theme and unit switches cross-fade with `document.startViewTransition` where supported. The sheet and drawer use the exit-presence hook.
- **Reduced motion.** All of it is off under reduce, verified by `getAnimations()`. axe runs after animations settle, as movie-ranking-v2 does.

```gherkin
Scenario: A refresh animates only what changed
  Given the dashboard is showing 47°F
  When now.json refreshes to 49°F
  Then the hero counts to 49°F and other cards do not re-animate
```

```gherkin
Scenario: Reduced motion turns it all off
  Given prefers-reduced-motion is reduce
  When the dashboard loads and the theme is switched
  Then no animations run and the switch is instant
```

### C8: Sun-arc and moon-phase visual for the sky card
*About 240 lines. Depends on: C1.*

The Sky card's text gains a visual:
- **Sun arc.** A half-ellipse from sunrise to sunset with the sun's current position, civil twilight as soft ends, and golden-hour segments in `--sky-dusk`. "8 h 22 min, 21 s longer than yesterday" stays as text.
- **Moon.** The moon drawn at its illuminated fraction and waxing or waning side, as an SVG terminator path from `almanac.json`.
- **Accessibility.** Both are `role="img"` with a full text label. The sun eases along the arc on first view only.

```gherkin
Scenario: The sun sits where it is
  Given fixtures at 10:00 on Dec 25
  When the sky card renders
  Then the sun marker is at the arc position for 10:00 and the label states the time to sunset
```

### C9: Day detail sheet from the 7-day outlook
*About 300 lines. Depends on: C5.*

Selecting a day in the 7-day outlook opens a detail sheet: a bottom sheet on a phone, a side panel on desktop, using the existing `useDialog`.
- **Content:** that day's hourly meteogram (reusing C5's chart over 24 h), the NWS day and night narrative, sunrise and sunset, the tide highs and lows for the day, and the normal and record from `climate.json` where available.
- **Navigation:** swipe or arrow keys move between days, and focus returns to the day row on close.

```gherkin
Scenario: Open a day
  Given the 7-day outlook
  When the owner selects Saturday
  Then a sheet shows Saturday's hourly chart, narrative, sun times and tides, and Escape returns focus to Saturday
```

### C10: Calmer freshness and severity-styled alerts
*About 220 lines. Depends on: C1.*

- **Freshness.** It moves to a small dot and relative time beside the station name ("Port Townsend · 3 h ago"). It turns amber only when stale, and gets an explanation in a tooltip and popover rather than a bold outlined chip.
- **Alerts.** They get severity styles from the `--signal-*` tokens: advisory (amber), watch (orange) and warning (red), each with an icon, an "until 6 PM tomorrow" countdown and a stack when there are several. The banner names the most severe alert and says "+2 more".
- **Live updates.** Opening a new alert since the last visit gets one `--motion-settle` attention pulse, and none under reduced motion.

```gherkin
Scenario: Several alerts stack by severity
  Given a Gale Warning and a Coastal Flood Advisory
  When the banner renders
  Then the warning is shown first in the warning style with "+1 more"
```

### C11: Accessibility pass: forced colours, 200% zoom and chart data tables
*About 260 lines. Depends on: C4.*

- **Forced colours.** `@media (forced-colors: active)` maps every token to system colours. Charts keep their lines visible with `CanvasText`, and heatmap cells keep labelled patterns.
- **Text scaling.** At 200% text zoom (and 320 CSS px reflow), no content is clipped and no horizontal scroll appears except in the radar and the calendar, which scroll by design. This is checked by a Playwright test at `zoom: 2`.
- **Charts.** Each chart (the 48 hours, tides, the month and the water year) gets a "Show as table" disclosure with the same data, so every chart has a non-visual equivalent.
- **Focus.** A visible focus ring token, checked at 3:1 against every surface.

```gherkin
Scenario: Forced colours keep charts readable
  Given forced-colors is active
  When the dashboard renders
  Then chart lines and axes use system colours and axe passes
```

```gherkin
Scenario: Reflow at 320 px
  Given a 320 px wide viewport at 200% text
  When the dashboard renders
  Then no card scrolls horizontally except the radar and the last-year calendar
```

### C12: Front-end performance budget in CI
*About 160 lines. Depends on: none.*

Keep the identity work fast on a phone:
- **Bundle budget.** A build-size check in CI: gzipped JS ≤ the 2026-12-25 baseline + 25 kB and CSS ≤ baseline + 10 kB, recorded in `web/budget.json`.
- **Lab check.** A Playwright test on the preview build, with a throttled CPU (4×) and slow 4G, asserting LCP < 2.0 s, CLS < 0.05 and no long task over 200 ms after load, using `PerformanceObserver`.
- **Motion performance.** Animations touch only `transform` and `opacity`. A lint rule rejects animated layout properties in `styles/motion.css`.

```gherkin
Scenario: The budget holds
  Given the production build
  When the budget check runs
  Then JS and CSS are within budget and the lab LCP is under 2.0 s on throttled mobile
```
