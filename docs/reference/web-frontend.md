# Reference: Web Frontend

The dashboard is a React 18 + strict TypeScript + Vite single-page app in `web/` (ADR-0016).

| Command (from repo root) | Purpose |
|---|---|
| `npm --prefix web ci --ignore-scripts` | Install exact-pinned dependencies (`web/.npmrc` sets `ignore-scripts`, `save-exact`) |
| `npm --prefix web run dev` | Vite on `:5173`, proxying `/api` and `/healthz` to the API on `:8100` |
| `uv run python scripts/export_openapi.py` | Write `web/openapi.json` from the FastAPI app (`--check` fails if stale) |
| `npm --prefix web run generate:api` | Regenerate `web/src/api/dist/schema.generated.ts` from `web/openapi.json`. Every other web script runs it first |
| `npm --prefix web run lint` / `typecheck` / `test` / `build` | ESLint, `tsc --noEmit`, Vitest, production build |
| `npm --prefix web run test:e2e` | Playwright (Pixel 7 + desktop Chromium) with axe WCAG AA checks; starts the API and Vite itself |

## Conventions

- **Tokens only.** Components use the semantic custom properties in `web/src/styles/tokens.css` (`--surface-*`, `--text-*`, `--status-*`, `--space-*`, `--z-*`). `platform-ci invariants` fails on undefined `var(--token)` references.
- **Tideline identity (ADR-0027).** The colour roles are sky, water, evergreen, driftwood and signal, in OKLCH. Each is one `light-dark()` pair, so the theme blocks only set `color-scheme`. The semantic names above alias the roles.
  - `styles/tokens.test.ts` checks every declared text/surface pair in both themes (4.5:1 for text, 3:1 for graphics). Add a pair when you add a coloured-text use.
  - Durations and easing come from `--motion-quick` (140 ms), `--motion-settle` (360 ms), `--motion-drift` (900 ms) and `--ease-weather`.
  - `styles/motion.css` turns everything off under reduced motion, except an element marked `data-motion="essential"`. Script-driven motion uses `useReducedMotion()` from `lib/motion.ts`.
- **Data-viz scales.** `--viz-cold-*`, `--viz-neutral`, `--viz-warm-*` (diverging, temperature anomaly) and `--viz-rain-*` (sequential) are in `tokens.css`. Only `--viz-neutral` changes at night. Every coloured cell also has a text label, so colour is never the only cue.
- **One stylesheet per domain** under `web/src/styles/`, each well under 300 lines.
- **Day/night themes.** The night palette applies under `prefers-color-scheme: dark` unless `data-theme="day"` is set on `<html>`; `data-theme="night"` forces it. Under the `System` choice, `ThemeProvider` sets `data-theme` from civil dusk and dawn in `almanac.json` (TASK-0022); `Day` and `Night` override it.
- **SI in, the owner's units out.** API values are SI; convert only in `web/src/lib/units.ts` (ADR-0022), which follows the `US`/`Metric` choice. Missing values render as `—`, never `0`.
- **Profile menu (TASK-0061, TASK-0112, ADR-0034).** The header holds only the title and one avatar button. Its menu (`web/src/profile/ProfileMenu.tsx`) has four groups, separated by rules, in DOM and visual order:
  1. **Identity:** the initial, "Signed in as", the email, and the service status as a line.
  2. **Display:** a labelled region holding Units, Theme and Backdrop.
  3. **Go to:** a navigation with the Data explorer row.
  4. **Sign out:** a quiet text button.
  - **Controls that fit (TASK-0113).** Each row is a size container.
    - Units and Theme have equal-width segments that never wrap. They sit beside their label from 19 em, under it below that, and become a list with a check on the chosen choice below 9.5 em (Units) or 14.5 em (Theme).
    - Backdrop is four preview tiles (`.backdrop-thumb`, drawn from the sky, season and water tokens, with no images), two by two and one column below 12 em.
    - Because the queries are in em, they follow the text size. `e2e/menu-fit.spec.ts` checks that nothing wraps, clips or leaves the panel at 320, 412 and 1280 px, in both themes, at 100 % and 200 % text.
  - **Phone sheet (TASK-0114).** Under 600 px the menu is a bottom sheet, at most 85 dvh, scrolling inside with `overscroll-behavior: contain`. It has a sticky grab handle that is a **Close** button.
    - The scrim is a real `.profile-scrim` element, because a popover's `::backdrop` lets taps through to the links below. A tap on it is an outside tap: it closes the sheet and returns focus to the avatar, deferred past the click's own focus change.
    - On opening, focus goes to the first control, not the handle.
  - **Height (TASK-0120).** On wider screens the anchored panel is capped at the room below the header (`100dvh − 3.75rem − space-3`) and scrolls inside, so Data explorer and Sign out stay reachable on a short window. `e2e/profile-sheet.spec.ts` checks it at 1280 × 600.
  - **Forecast (TASK-0120).** A Display row, `ForecastToggle` (`forecast/ForecastSourceContext.tsx`), **Best** or **NWS**, saved as `lw.forecast`.
    - `useHourly` and `useDaily` apply it, so Hero, Next48, Outlook, the day sheet and the backdrop all draw the same numbers. NWS swaps in the documents' `temperature_nws_c`, `precip_probability_nws_pct` and the days' `*_nws_*` values (`hoursAsNws`, `daysAsNws` in `forecast/selection.ts`).
    - Next48 shows `sourceLines`, one line for temperature and one for rain chance when another source is in use. The verification card lists the picks with "In use" badges.
  - The menu is a native `popover="auto"`, placed by CSS anchor positioning where supported. Elsewhere, including jsdom, a `data-open` panel follows the same rules: Escape, an outside click and focus leaving close it, and focus returns to the button.
  - On phones it is a full-width sheet under the header. A red dot on the button, and its accessible name, flag an unhealthy service.
  - In Playwright, use `openProfile(page)` from `e2e/models.ts`. It waits for the ease-in to finish, so axe sees the final colours.
- **Performance budget (TASK-0073).** `web/budget.json` records the gzipped entry JS (including `sw.js`) and CSS, measured on 2026-12-25 before the PRD-0011 visual work.
  - `e2e/budget.spec.ts` allows +25 kB of JS and +10 kB of CSS on top of that baseline. `e2e/perf.spec.ts` throttles a phone (4× CPU, slow 4G) and requires LCP under 2.0 s, CLS under 0.05 and no long task over 200 ms after load.
  - Both run in the `pwa` Playwright project against the production build.
  - **First paint.** `useFirstPaint` (`src/FirstPaint.tsx`) keeps the cards hidden behind a skeleton until every file the first screen shows has settled, for at most 1.5 s: `now.json`, `alerts.json`, `hourly.json`, `nowcast.json`, `climate.json` and `planner.json`. That way a late alert banner never pushes the page down, and the hero never grows after first paint. A late "vs normal" chip or nowcast line used to grow the hero by a line, and on a phone that pushed the 48-hour card off screen (CLS 0.24). The hidden cards mount at the same time, so `fetchReadModel` shares the requests.
  - Animations and transitions may only touch `transform`, `opacity` and discrete properties. `src/styles/motion-lint.test.ts` fails on layout properties in any `@keyframes` or `transition`.
- **Condition icons (TASK-0067).** `icons/WeatherIcon.tsx` draws 12 conditions: clear, partly, cloudy, drizzle, rain, heavy-rain, showers, sleet, snow, fog, wind and thunder. Clear, partly and showers have night variants.
  - The outlook's icon comes from `forecasts/periods.py` (`daily.json`). The hero's comes from `lib/conditions.ts` `conditionFromText`, which mirrors the Python rules. `tests/fixtures/icon_cases.json` is run against both, so they cannot drift.
  - Forecast hours use `conditionFromHour`.
  - Icons are `aria-hidden`, with the words beside them. The sun turns and rain falls only when motion is welcome.
- **Living sky (TASK-0063).** The hero's gradient comes from `lib/sky.ts`'s pure `skyStops(now, almanacDays, conditions)`.
  - Keyframes are night at civil dawn, dawn at sunrise, day 90 min later, then the mirror at sunset and civil dusk.
  - Cloud cover desaturates the sky, rain and snow cool and darken it, and fog greys it.
  - Both themes are emitted as `light-dark()` pairs in `--hero-sky-top` and `--hero-sky-bottom`. These are registered with `@property` so they cross-fade over `--motion-drift`.
  - Every stop stays near its theme's card lightness, so there is no scrim. `lib/sky.test.ts` sweeps every 10 minutes across five conditions and requires hero text at 4.5:1 in both themes.
  - The rain or snow layer exists only with no motion preference, while it is wet now, and while the tab is visible (`data-precip`).
- **Today in a sentence (TASK-0064).** The server picks and orders the clauses (`now.json` `summary`). `summary/phrase.ts` only words them: each clause in the owner's units, rounded to the hour in the site zone ("about 11 PM", "tomorrow morning"), with a rain peak joined to its rain clause. Tide times are exact. Frost (TASK-0081) reads "Frost likely after 2 AM (low 31°F, clear and calm)", or "Hard freeze" or "Killing freeze" for the colder levels. It adds "dry air, so little visible frost" when the dew point is above 0 °C.
- **Sections and layout (TASK-0065).**
  - **Sections.** The cards are grouped under four `<section>`s: Now (labelled by the hero's `h2`), Coast, Sky and Climate. Card titles are `h3`, while dialogs keep `h2`.
  - **Nav.** `layout/SectionNav.tsx` is a sticky chip row under the header. A chip scrolls to its section (instantly under reduced motion), focuses the heading and sets the hash. `useScrollSpy` marks the current chip with `aria-current`, and at the page's end the last section is current. A scroll-driven hairline shows progress where supported.
  - **Header pill.** `HeaderTemp` repeats the hero's temperature and condition once the hero is behind the sticky bars. The hero publishes them through `HeroSnapshotProvider`.
  - **Grid.** Each section is a size container. From a 56rem container, cards sit in two columns, with the banner, the outlook, the radar, the last year and lone cards spanning both. From 72rem they sit in three phone-width columns.
  - **Order.** DOM order always matches visual order.
- **Motion system (TASK-0068).**
  - **Reveal.** `lib/useReveal.ts` handles cards that arrive by scrolling. Cards on screen at first paint get `data-reveal="none"` and never animate, so reveals cannot delay LCP. Cards below rise and fade in once, staggered 40 ms within their row. The 48-hour temperature line and the tide curve draw on as they reveal (`data-draw`, `pathLength=1`).
  - **Changes.** `lib/useTween.ts` counts the hero temperature to a new value on refresh, while the accessible name stays the final value.
  - **Switches.** `lib/viewTransition.ts` cross-fades theme and unit switches where supported.
  - **Dialogs.** The alert and history dialogs ease in and out with `@starting-style` and `allow-discrete`, with no JS exit hook.
  - **Reduced motion.** Under reduced motion none of this runs.
  - **Tests.** `e2e/settle.ts` reveals every card and waits for finite animations before axe runs.
- **Meteogram (TASK-0066).** `Next48` composes `meteogram/Meteogram.tsx`, `meteogram/useScrub.ts` and `meteogram/MeteogramTable.tsx`.
  - **Geometry.** All of it is pure, in `meteogram/layout.ts`, with Vitest tables.
  - **Rows.**
    - Temperature: an area with a dashed feels-like line.
    - Rain: bars by intensity (`--water-1..4` at 0.5, 2.5 and 7.5 mm/h), with chance as a line on the right axis.
    - Wind: an arrow every 3 h, scaled by speed, with a gust tick.
  - **Icons.** A condition icon (`conditionFromHour`) sits over every third hour.
  - **Night and now.** Night is shaded from civil dusk to civil dawn (`nightIntervals(..., civil)`), and a dashed line marks now.
  - **Scrubbing.** Arrow keys move an hour, PageUp/PageDown six, Home/End to the ends. Pointer drags announce through a polite live region at most every 500 ms, while keyboard moves are announced by the slider's `aria-valuetext`.
  - **Table.** "Show as table" holds every hour's numbers.
  - **Labels.** Axis labels thin to every 12 h under 400 px.
- **Sun arc and moon (TASK-0069).**
  - **Geometry.** `sky/arc.ts` holds the pure geometry: the sun's daylight fraction and its point on a half-ellipse, golden-hour and twilight segments, spoken durations, and the moon's lit path (limb semicircle plus an elliptical terminator of x radius `|1 - 2k| r`).
  - **Sun arc.** `sky/SunArc.tsx` is a `role="img"` labelled, for example, "Sun 24% through the day; sets 4:21 PM, in 6 h 21 min". Before sunrise it reads "Sun rises in 1 h 10 min, at 7:59 AM". The sun eases along the arc the first time it is on screen, and never under reduced motion.
  - **Moon.** `sky/MoonPhase.tsx` is labelled "Waxing Gibbous, 92% lit". The `--moon-lit` and `--moon-shadow` tokens are tested at 3:1 against each other.
- **Day detail sheet (TASK-0070).** Each 7-day row is a button that opens `outlook/DaySheet.tsx`, a native `<dialog>` that is a bottom sheet under 600 px and a right-side panel above that.
  - **Contents.** The day's meteogram (local midnight to midnight, from `hourly.json`, or "Hourly detail starts closer to the day"), the NWS day and night narratives, sunrise and sunset from the almanac, and that day's tide highs and lows. The pure selectors live in `outlook/dayData.ts`.
  - **Navigation.** Previous and next buttons, left and right keys (outside the chart's slider) and a sideways swipe move between days. Closing returns focus to the row of the day last shown.
  - **Rendering.** Closed, the dialog is empty.
- **Freshness and alerts (TASK-0071).**
  - **Freshness.** It reads "Port Townsend · 12 min ago" beside a small dot. The dot is green while fresh and amber once aging, and the word "stale" appears once stale. A "?" button opens a short note about the station and when the next hourly update is due.
  - **Severity.** `lib/alerts.ts` assigns each alert a severity from its event name, falling back to the NWS severity: warning (`--signal-warning`, triangle), watch (`--signal-watch`, diamond) or advisory (`--signal-advisory`, circle, which also covers statements). It ranks warnings, then watches, then advisories, each by onset.
  - **Banner.** It shows the first alert with "until 6 PM tomorrow" (from `ends`, else `expires`) and "+N more". An alert not seen before on this device (`lw-seen-alerts`) pulses once, and never under reduced motion.
- **Accessibility pass (TASK-0072).**
  - **Forced colours.** `styles/a11y.css` redraws charts under `forced-colors: active` in system colours: lines, axes and markers in `CanvasText`, bars in `Highlight`, shading transparent. The last-year heatmap carries its bins as patterns, solid at the ends, striped in between, and dashed for colder.
  - **Tables.** Every chart has a "Show as table" disclosure (`charts/ChartTable.tsx`): the 48 hours, tides, the month and the water year.
  - **Labels.** Chart labels are HTML over the SVG (`ChartFrame` in `ChartLabels.tsx`, with `thinLabels` in `lib/chartLabels.ts`, TASK-0095). They stay at `--text-xs` (12 px) however far the viewBox is scaled. Labels that would overlap at the drawn size are dropped: a king tide first kept, axis values first dropped.
  - **Focus.** Focus rings use `--focus-ring` everywhere.
  - **Tests.** `e2e/a11y.spec.ts` checks forced colours with axe, reflow at 320 CSS px and 200% (no card scrolls sideways except the radar and the calendar), and the tables.
- **Generated API types.** Import types from `src/api/dist/schema.generated.ts` through `src/api/client.ts`.
  - The file is a git-ignored build artifact. `dev`, `build`, `typecheck`, `lint` and `test` all regenerate it from the committed `web/openapi.json`, so it cannot drift.
  - `web/openapi.json` itself is drift-checked by `uv run python scripts/export_openapi.py --check` in pre-push and CI.
  - It stopped being committed when it outgrew the 500-line limit (ADR-0002), which every new endpoint would otherwise hit. It lives under `dist/`, which the platform-ci and spec-ops file-limit scanners skip as build output.
- **Authenticated calls.** Use `apiFetch` from `src/api/session.ts` for every API and `/data/*.json` read. It sends cookies, adds `X-CSRF-Token` on unsafe methods, and coalesces concurrent `401`s into one refresh. See [Owner Sign-In](owner-sign-in.md).

- **External origins (TASK-0023).** The browser itself calls only RainViewer, and only for the radar card. It fetches the index from `https://api.rainviewer.com/public/weather-maps.json` (`credentials: "omit"`, no referrer) and loads tiles from `https://tilecache.rainviewer.com` as `<img referrerPolicy="no-referrer">`. Both send `Access-Control-Allow-Origin: *`. Every other read is same-origin. Both hosts are allowed by the site's Content-Security-Policy (`infra/csp.json`, TASK-0053), which is all `'self'` apart from `img-src https://tilecache.rainviewer.com` and `connect-src https://api.rainviewer.com`. The Vite dev and preview servers send the same policy, and `e2e/test.ts` fails any test whose page reports a `securitypolicyviolation`. In dev only, Vite's own injected tags carry a fixed nonce that the dev policy allows. Playwright routes both hosts to fixtures (`e2e/models.ts`).

## Session gate

The site is private (ADR-0026). In production CloudFront redirects unsigned page loads before the SPA is even served, so `src/SessionGate.tsx` (wrapping `<App/>` in `main.tsx`) is the second line of defence. It covers a cached tab with an expired `lw_site`, a session revoked while the page is open, and local dev, where there is no edge.

| `GET /api/v1/auth/me` | The gate renders |
|---|---|
| pending | `DashboardSkeleton`: placeholders with `aria-busy`, no data (a cold Lambda can take seconds) |
| `200` | the app, with the owner available through `useOwner()` |
| `401` (after the single refresh attempt) | only "Signing you in…", then `location.assign(resumeUrl())`, which goes to `/api/v1/auth/resume?return_to=<path + query>` |
| `403` | only "This site is private", with **Sign out** |
| network error, with a remembered owner | the app from the cached read models, under `Offline · showing data from 07:40` (the cached `now.json` time); the `online` event rechecks |
| network error without one, or `5xx` | "Service unavailable", with **Retry** |

- **Session lost.** When any `apiFetch` call is still `401` after the refresh attempt, `onSessionLost` fires. While the app is open, the gate's handler swaps in the signing-in screen and goes to resume for the same page.
- **Sign out.** First delete every `lw-*` cache and `lw-owner`. Then `POST /api/v1/auth/logout` and resume for `/`. With the refresh cookie gone, that goes straight to sign-in. A `401` or `403` session check clears them too.
- **Navigation.** All full-page navigation goes through `navigation.assign` in `session.ts`, so tests can observe it.
- **No weather before the gate opens.** Nothing outside `<SessionGate>` renders weather, the location label or the owner menu.
- **PWA (TASK-0020).** A verified session stores `lw-owner` (the `sub` only) in `localStorage`. The offline path needs both a network error and that remembered owner.

## Offline and install (TASK-0020)

`src/offline/sw.ts` is built to `/sw.js` by a second Rollup input in `vite.config.ts`. It is registered after `load` in production builds only, so the dev server is never cached. Its policy is in `offline/strategy.ts`, which is pure and tested in `offline.test.ts`:

| Request (same origin, `GET`) | Strategy |
|---|---|
| navigations, `/data/<name>.json` | network-first. A network *error* falls back to the cache (navigations to the cached `/`); a `401`, `302` or `5xx` passes through |
| `/assets/*` (hashed), the manifest and icons | cache-first |
| `/api/*`, `/healthz`, `/sw.js`, anything else, any other method or origin | bypass (not handled) |

- **What is stored.** Only `200` same-origin responses that were not redirected (`cacheable`). So the gate's `302` and `401` always reach the app.
- **Install.** The worker caches `/`, the `/assets/*` files its HTML names, the manifest and the icons into `lw-shell-<build>`. On activate, it deletes older `lw-*` caches.
- **Manifest.** `public/manifest.webmanifest`, linked with `crossorigin="use-credentials"` because the page paths are gated. Icons come from `scripts/build_icons.py`, and `tests/test_icons_properties.py` checks that the committed files match it.
- **e2e.** `e2e/pwa.spec.ts` runs in the `pwa` Playwright project against `vite preview` (port 4173), with routes on the context so the worker's own fetches are stubbed.

## Data explorer (TASK-0076)

The owner's Data page lives at `/#/explore` (ADR-0028). It is a hash route, so the edge and the session gate need no change, and `/data/*` stays the read-model path.

- **Routing.** `explore/route.ts` holds the view in the hash (`v` variable, `s` stations, `r` preset or `from`/`to` dates, `b` brush, `view`). `useIsExplore()` switches `App.tsx` between the dashboard and the explorer. `useHashView()` rewrites the hash in place with `replaceState`, so picking things adds no history entries.
- **Lazy loading.** `App.tsx` loads `explore/Explorer.tsx` with `React.lazy`, and the explorer imports its own `styles/explorer.css`. Both land in their own chunk. `e2e/budget.spec.ts` checks that no entry file contains the explorer's `lw-explorer` marker.
- **Ways in and out.** The profile menu's "Data explorer" link pushes `#/explore`, so Back and "← Dashboard" both return to the dashboard. The dashboard is unmounted while exploring, so there is only ever one `<main id="main">`.
- **Data.** `explore/api.ts` calls `/api/v1/stations`, `/series` and `/coverage` with the generated OpenAPI types ([Data Explorer](data-explorer.md)).

## Dashboard

Cards read the static read models through `useReadModel(name)` (`web/src/useReadModel.ts`). It refreshes every 5 minutes and on `visibilitychange`, and keeps the last good document when a refresh fails. See [Use the dashboard](../how-to/use-the-dashboard.md).

| Component | Reads | Task |
| --- | --- | --- |
| `Hero` (`FreshnessChip`, `WindCompass`). `styles/hero-phone.css` (TASK-0127, ADR-0037) makes `.hero-main` a grid in a `20rem ≤ width < 56rem` section: the temperature spans two rows beside the condition and a 3.5rem compass. Elsewhere it is the flex row | `now.json` | TASK-0017, TASK-0127 |
| `Next48` (geometry in `lib/chart.ts`) | `hourly.json`, `almanac.json` | TASK-0018 |
| `SkyCard` (`MoonIcon`, `TonightLines`) | `almanac.json`, shared with `ThemeProvider`. `TonightLines` (`web/src/sky/tonight.ts`) words `tonight`: at most an aurora line (Kp in SWPC's thirds, e.g. "6+") and a stargazing line, in the home zone, and nothing when both are null | TASK-0022, TASK-0125 |
| `AlertBanner` (a `<dialog>` with every alert). The banner reads the event, its local end (`untilText`) and the first area (`bannerArea`); the NWS headline, which repeats the event and its dates, is only in the dialog (TASK-0098) | `alerts.json` | TASK-0019, TASK-0098 |
| `Outlook` (`icons/WeatherIcon`, scale in `lib/outlook.ts`) | `daily.json` | TASK-0019 |
| `coast/TideCard` (maths in `coast/tideCurve.ts`; reuses `AlertDialog`). The next king high within 24 h is said in words under the height (`kingAhead` and `whenWord`, TASK-0097) | `tides.json`, `alerts.json`, `almanac.json` | TASK-0021, TASK-0097 |
| `coast/MarineCard` (formatting in `coast/marine.ts`) | `marine.json` | TASK-0024 |
| `radar/RadarCard` (maths in `radar/frames.ts`; coastline in `radar/coast.json` from `scripts/build_coastline.py`) | RainViewer (browser, not a read model) | TASK-0023 |
| `history/HistoryHeatmap` (layout and bins in `history/calendar.ts`). The first line is the 30-day summary (`last30` and `last30Text` in `history/last30.ts`, TASK-0099). The **Open a day** date picker opens the same drawer at full size: the 14 px cells' WCAG 2.5.8 equivalent (TASK-0096) | `history.json` | TASK-0025, TASK-0096, TASK-0099 |
| `climate/ClimateCard`, and the hero's `+6°F vs normal` chip (`temperatureDelta` in `lib/units.ts`) | `climate.json` | TASK-0026 |
| `climate/WaterYearCard` (`rainTotal` in `lib/units.ts`) | `climate.json` `water_year` | TASK-0027 |
| `verification/VerificationCard` (`best`, `biasText`, `pendingText` and `skillText` in `verification/rank.ts`) | `verification.json` | TASK-0059 |
| `garden/GardenCard` (`gddText`, `chillText` and `degreeDays` in `garden/text.ts`): degree days against normal (°C-days in Metric), chill hours (estimated hours noted), and 6 cm soil now plus a daily strip with a table | `garden.json` | TASK-0083 |
| `outlook/GoodDay` in `Outlook` (types in `api/gardenModels.ts`) (`windowText`, `noneText` and `reasonText` in `outlook/plannerText.ts`): "Good day for…" lists each activity's next window in the site's zone, for example "Painting: tomorrow 11 AM–4 PM", or says plainly why none fits. A window opens that day's sheet, and closing returns focus to it. It renders nothing without the model | `planner.json` | TASK-0085 |
| `nowcast/NowcastStrip` in `Hero` (`nowcastText`, `announceKey`, `isStale` and `barScale` in `nowcast/text.ts`; types in `api/nowcastModel.ts`): 8 bars of the consensus rain rate, one per 15 minutes, with a sentence such as "Light rain starting in about 15 min, easing by 3:40 PM". A polite live region announces only a change of kind or start, never the first load. Bars scale with `transform` and do not animate under reduced motion, and a table holds the rates. The hero fetches `nowcast.json` with `now.json`, so the strip causes no layout shift. It is hidden when the model is missing or more than 45 minutes old | `nowcast.json` | TASK-0089 |
| `backdrop/AmbientBackdrop` and `backdrop/BackdropContext` (`readBackdrop` and `saveBackdrop` in `backdrop/choice.ts`). The page backdrop (ADR-0031): one fixed, `aria-hidden` layer at `z-index: -1` behind the cards. **Live sky** paints a full-height gradient from the hero's `skyStops`, floored by `backdropSky` in `lib/backdropPalette.ts` (TASK-0101, ADR-0032) so every stop sits at least 0.07 (light) or 0.14 (dark) in lightness from the page with chroma 0.03–0.12. It eases toward the page at the foot, and three radial auras at 0.35 opacity (light) or 0.45 (dark) drift over it by `transform` over 120–180 s. `backdrop/SkyDetail` (TASK-0105; `starOpacity` and `falling` in `lib/skyDetail.ts`) adds 40 fixed stars in the top half at night under less than 50 % cloud, brighter the clearer it is and twinkling by opacity, and 24 rain streaks or snowflakes falling by `transform` while it rains or snows. Under reduced motion the stars hold still and nothing falls; there is no lightning. The auras pause while the tab is hidden and do not animate under reduced motion. **Seasons** (TASK-0092; `seasonColour` and `seasonSky` in `lib/seasons.ts`) mixes four anchors in LCH by the local date (spring green on Mar 20, summer gold on Jun 21, autumn rust on Sep 22 and winter slate on Dec 21, mirrored as `--season-*` in `tokens.css`), leaned 30 % toward the sun phase, then floored the same way. Over it sit two still SVG hills in the bottom 34 vh, filled by `hillColour` (the season's colour in both themes, as `--hill`) at 0.55 and 0.8 opacity (TASK-0103). **Tideline** (TASK-0093; `backdrop/TidelineWaves`, with `levelNow`, `normalised` and `wavePath` in `coast/tideLevel.ts`) draws three SVG waves in the bottom 40 vh of the page in `--water-2` and `--water-3`, at 0.4–0.6 opacity. Their baseline rises with the tide: a water-level observation under 20 minutes old, else cosine interpolation between `tides.json` extremes, scaled to the day's range and moved by `translateY` over 12 vh. The waves drift sideways by `transform` and stay still under reduced motion. `waveShape` (TASK-0104) sets the front wave's amplitude from `marine.json`'s current wave height (3 at a flat calm to 9 at 2 m or more; the mid and back layers are 1.25× and 1.5×) and its drift from `now.json`'s wind (40 s calm to 16 s at 15 m/s, as `--wave-drift`; the others 1.5× and 2.25× slower). **Minimal** renders nothing. The choice is saved per device in `localStorage` as `lw_backdrop`, defaults to Minimal, and is mirrored to `html[data-backdrop]`, which gives section titles a page-coloured plate. The picker is the profile menu's Backdrop tiles | `now.json`, `hourly.json`, `almanac.json`, `tides.json`, `marine.json` | TASK-0091, TASK-0092, TASK-0093, TASK-0101, TASK-0102, TASK-0103, TASK-0104, TASK-0105 |
| `offline/OfflineNotice` (`offline/snapshot.ts`) | the cached `now.json` | TASK-0020 |

Preferences (`lw.units`, `lw.theme`) go through `lib/storage.ts`, which tolerates blocked storage.
