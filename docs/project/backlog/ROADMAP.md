# Delivery Roadmap

## Execution Plan & PR Groups

Each task is one commit (conventional subject plus a `SpecOps-Task: TASK-XXXX` trailer) on the group's branch, and each group is one PR. Backlog transitions (`refined/` to `complete/`, `PRIORITY.md`) happen only on `main` or `chore/*` after a group merges (ADR-0005). Groups run in order; groups marked *upstream* run in the named repository's own SpecOps flow and can proceed in parallel.

| Group | Branch | Tasks (one commit each, in order) | Depends on | Needs from the owner |
|---|---|---|---|---|
| **A: Foundation** | `feat/m1-foundation` | TASK-0001 workspace + platform-ci, TASK-0003 web shell, TASK-0004 `dev.py` | — | — |
| **B: Location & NWS provider** | `feat/m3-location-and-nws` | TASK-0008 home location privacy, TASK-0009 NWS adapter + fixtures | A | — |
| **C: Observation store & archive** | `feat/m3-observation-store` | TASK-0010 observation store + run ledger, TASK-0032 payload archive + replay | B | — |
| **U1: platform-cdk scheduling** *(upstream)* | in `srmccray/platform-cdk` | TASK-0005 `createScheduledInvocation` + release | — | Release review |
| **U2: identity-service client** *(upstream)* | in `srmccray/identity-service` | TASK-0035 `local-weather-web` client | — | identity-service deploy |
| **D: Owner sign-in** | `feat/m2-owner-sign-in` | TASK-0007 BFF routes + owner-exact location | A, B, U2 | — |
| **E: Hosting & first deploy** | `feat/m2-hosting` | TASK-0006 WeatherStack, then SPIKE-0002 measured on live Neon | C, U1 | AWS bootstrap, OIDC role stack, DNS/ACM, Neon project, GitHub secrets |
| **F: Collection foundation** | `feat/m3-collection` | TASK-0042 CI address check, TASK-0043 archive bucket + collector IAM/timeout, TASK-0045 slim image, TASK-0011 collector + freshness (turns the hourly schedule on), TASK-0044 run/staleness alarms | E | Confirm the SNS alert email |
| **U3: platform-cdk site gate** *(upstream)* | in `srmccray/platform-cdk` | TASK-0036 `viewerGate` on `createEdgeRouting`, release 0.3.0 | — | Release review |
| **U4: platform-ci gated smoke** *(upstream)* | in `srmccray/platform-ci` | TASK-0037 `--spa-expect-redirect` + workflow inputs | — | — |
| **P: Private site** | `feat/m3-private-site` | TASK-0038 site cookie + silent resume (ADR-0026), TASK-0039 owner-only API, TASK-0040 SPA gate, TASK-0041 WeatherStack cutover | D, E, U3, U4 | Seed `SITE_SESSION_KEYS` |
| **F2: Forecasts & read models** | `feat/m3-forecasts` | TASK-0012 NWS forecast vintages, TASK-0049 Open-Meteo models, TASK-0031 static read models, TASK-0034 vintage pruning | F, P | Complete (#32) |
| **G: Alerts** | `feat/m3-alerts` | TASK-0013 alerts + history + `alerts.json`, TASK-0033 15-minute digest poller | F2 | Complete (#37, #38) |
| **H: More sources & backfill** | `feat/m3-sources-backfill` | TASK-0014 tides, TASK-0015 air quality, TASK-0016 history backfill | F | Complete (#41, #43) |
| **I: Now & Next UI** | `feat/m4-now-and-next` | TASK-0017 hero, TASK-0022 sun/moon (moved from J), TASK-0018 48-hour chart, TASK-0019 7-day + alerts banner; TASK-0020 PWA last | F2, G | Complete (#45, #56) |
| **J: Coast & Sky** | `feat/m5-coast-and-sky` | TASK-0021 tide curve, TASK-0024 marine (PZZ133 + PZZ134), TASK-0023 radar (no map library, so no ADR-0016 amendment) | H, I | Complete (#48) |
| **K: History & climate** | `feat/m6-history` | TASK-0025 rollups + heatmap, TASK-0026 normals/records, TASK-0027 water year | H | Complete (#52) |
| **U5: platform-cdk security headers** *(upstream)* | in `srmccray/platform-cdk` | TASK-0052 `securityHeaders` on `createEdgeRouting`, release 0.4.0 | — | Complete (platform-cdk #25, v0.4.0) |
| **U6: platform-ci revalidated static paths** *(upstream)* | in `srmccray/platform-ci` | TASK-0054 `static-revalidate-paths`, release 0.6.0 | — | Complete (platform-ci #11, v0.6.0) |
| **M: Hardening** | `feat/m7-hardening` | TASK-0050 partial-day fallback, TASK-0051 history-gap alarm, TASK-0053 CSP (after U5), TASK-0055 PWA cache headers (after U6), TASK-0056 phone check last | K, U5, U6 | Complete (#72, #73, #74) except TASK-0056: owner's phone |
| **N: Forecast verification** | `feat/m8-verification` | TASK-0057 temperature MAE/bias, TASK-0058 rain Brier score, TASK-0059 "Who forecasts my house best?" card | M | Complete (#75); scores rank from about 2027-03-25 |
| **O1: Profile & identity** | `feat/m9-profile-and-identity` | TASK-0061, TASK-0062, TASK-0073: Profile menu, Tideline tokens + ADR-0027, performance budget (the baseline is taken before the visual work) | — (independent of M and N) | Complete (#61) |
| **O2: Glance** | `feat/m9-glance` | TASK-0067, TASK-0063, TASK-0064: Condition icons, living-sky hero, plain-language summary | O1 | Complete (#63) |
| **O3: Layout & motion** | `feat/m9-layout-and-motion` | TASK-0065, TASK-0068: Sections, nav and desktop grid; the motion system | O2 | Complete (#64) |
| **O4: Data visuals** | `feat/m9-data-visuals` | TASK-0066, TASK-0069, TASK-0070: Meteogram, sun arc and moon, day detail sheet | O3 | Complete (#66) |
| **O5: Polish** | `feat/m9-polish` | TASK-0071, TASK-0072: Calmer freshness and alerts; the accessibility pass | O4 | Complete (#67) |
| **Q: Data explorer** | `feat/m10-data-explorer` | TASK-0075 series/coverage API, TASK-0076 page shell, TASK-0077 time series + coverage matrix, TASK-0078 calendar + wind rose, TASK-0079 raw viewer + CSV export (SPIKE-0074, ADR-0028) | N | Complete (#78, #80) |
| **R: Garden & outdoor** | `feat/m11-garden` | TASK-0081 frost tonight, TASK-0082 degree days + chill hours, TASK-0083 soil temperature + Garden card, TASK-0084 planner windows, TASK-0085 planner in the outlook (SPIKE-0080, ADR-0029) | Q | Complete (#82) |
| **S: Rain nowcast** | `feat/m12-nowcast` | TASK-0087 nowcast domain, TASK-0088 15-minute nowcast job, TASK-0089 hero strip (SPIKE-0086, ADR-0030) | R | Complete (#84, #86) |
| **T: Ambient backdrops** | `feat/m13-backdrops` | TASK-0091 layer + picker + Live sky, TASK-0092 Seasons, TASK-0093 Tideline (SPIKE-0090, ADR-0031; Radar glow dropped) | S | Complete (#88) |
| **U: UX review fixes** | `feat/m14-ux-fixes` | TASK-0095 legible chart labels, TASK-0096 24 px targets, TASK-0097 king tide in words, TASK-0098 shorter alert banner, TASK-0099 last 30 days summary (SPIKE-0094) | T | Complete (#90) |
| **V: Visible backdrops** | `feat/m15-backdrops` | TASK-0101 visible backdrops + check, TASK-0102 translucent cards, TASK-0103 Seasons landscape, TASK-0104 Tideline from the sea, TASK-0105 Live sky stars and weather (SPIKE-0100, ADR-0032) | U | Complete (#94) |
| **W: Collection fault tolerance** | `feat/m16-fault-tolerance` | TASK-0107 retrying transport, TASK-0108 classified ledger + recovered, TASK-0109 catch-up at :05, TASK-0110 alarm on three in a row (SPIKE-0106, ADR-0033) | V | Complete (#97) |
| **X: Profile menu revamp** | `feat/m17-profile-menu` | TASK-0112 grouped menu, TASK-0113 controls that fit + backdrop previews, TASK-0114 phone sheet (SPIKE-0111, ADR-0034) | W | Complete (#101) |
| **Y: Best-model forecast** | `feat/m18-best-model` | TASK-0117 dry hours in rain verification, TASK-0118 nightly selection, TASK-0119 blended read models, TASK-0120 provenance + Forecast setting (SPIKE-0116, ADR-0035) | X | Complete (#103) |
| **Z: Aurora and stargazing** | `feat/m19-night-sky` | TASK-0122 Kp forecast, TASK-0123 moon times + astronomical twilight, TASK-0124 tonight's window + aurora watch, TASK-0125 Sky card lines (SPIKE-0121, ADR-0036) | Y | Complete (#107) |
| **AA: Phone polish** | `feat/m20-phone-polish` | TASK-0127 wind beside the conditions, TASK-0128 phone hero + 48-hour headline on the first screen, TASK-0129 phone pass fixes (SPIKE-0126, ADR-0037) | Z | Complete (#109) |
| **L: Horizon** | later | Filed from the candidate slices in PRD-0009 (home station) once it is accepted | N | PRD acceptance, station hardware |

P runs before F2, so the static read models are never public (PRD-0010). F starts accumulating observations as soon as it merges, before any of the UI exists.

Refinement is just in time: each group's tasks are refined (on a `chore/` branch) before the group starts, keeping about 10 tasks in `refined/`.

## Milestone 1 (Ready): Platform Foundation, Guardrails and Local DX (`PRD-0001`, `PRD-0004`; `TASK-0001`, `SPIKE-0002`, `TASK-0003`, `TASK-0004`)
- **Bootstrap uv workspace, FastAPI health frontdoor and SHA-pinned platform-ci (`TASK-0001`)**
- **Spike: Validate composite storage (static read models, S3 archive, Neon) with a DSQL fallback (`SPIKE-0002`)**
- **Scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness (`TASK-0003`)**
- **Deliver dev.py up and doctor with offline recorded-fixture provider mode (`TASK-0004`)**

## Milestone 2 (Proposed): Hosting at weather.stephenmccray.com, Owner Sign-In and Location Privacy (`PRD-0002`, `PRD-0003`; `TASK-0005`, `TASK-0006`, `TASK-0035`, `TASK-0007`, `TASK-0008`)
- **Upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases (`TASK-0005`)**
- **Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com (`TASK-0006`)**
- **Register the local-weather-web OIDC client in identity-service (`TASK-0035`)**
- **Add Stateless Cookie BFF sign-in routes using identity-client (`TASK-0007`)**
- **Hold home location in SSM and expose only a coarse public location (`TASK-0008`)**

## Milestone 3 (Proposed): Public Weather Data Accumulation (`PRD-0004`, `PRD-0006`, `PRD-0007`; `TASK-0009`, `TASK-0032`, `TASK-0010`, `TASK-0011`, `TASK-0031`, `TASK-0012`, `TASK-0034`, `TASK-0013`, `TASK-0033`, `TASK-0014`, `TASK-0015`, `TASK-0016`)
- **Add the NWS provider adapter behind WeatherSourcePort with recorded fixtures (`TASK-0009`)**
- **Archive raw provider payloads to S3 and replay them to rebuild the database (`TASK-0032`)**
- **Create the observation time-series store with idempotent ingest and a run ledger (`TASK-0010`)**
- **Run the scheduled collector for nearby station observations and surface data freshness (`TASK-0011`)**
- **Publish dashboard read models as static JSON to S3 behind CloudFront after each collection (`TASK-0031`)**
- **Append forecast vintages from NWS and Open-Meteo models (`TASK-0012`)**
- **Prune forecast versions to verification lead times after 30 days (`TASK-0034`)**
- **Ingest NWS alerts for Island County and Admiralty Inlet with history (`TASK-0013`)**
- **Poll NWS alerts every 15 minutes without waking the database (`TASK-0033`)**
- **Ingest Greenbank tide predictions and Port Townsend water levels (`TASK-0014`)**
- **Ingest air quality and wildfire smoke indicators (`TASK-0015`)**
- **Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge (`TASK-0016`)**

## Milestone 4 (Proposed): Now and Next Dashboard (`PRD-0005`; `TASK-0017`, `TASK-0018`, `TASK-0019`, `TASK-0020`)
- **Serve the Now read model and render the current-conditions hero (`TASK-0017`)**
- **Render the next-48-hours chart with temperature, rain and wind (`TASK-0018`)**
- **Render the 7-day outlook with NWS narrative and an alert banner (`TASK-0019`)**
- **Make the dashboard an installable PWA with offline last-known snapshot (`TASK-0020`)**

## Milestone 5 (Proposed): Coast and Sky (`PRD-0006`; `TASK-0021`, `TASK-0022`, `TASK-0023`, `TASK-0024`)
- **Render the tide curve with king-tide and coastal-flood flags (`TASK-0021`)**
- **Compute sun, moon, daylight and golden hour locally (`TASK-0022`)**
- **Add an animated radar loop centred on Whidbey Island (`TASK-0023`)**
- **Add marine conditions for Saratoga Passage and Admiralty Inlet (`TASK-0024`)**

## Milestone 6 (Proposed): History, Climate and Almanac (`PRD-0007`; `TASK-0025`, `TASK-0026`, `TASK-0027`)
- **Roll up daily summaries and render a calendar heatmap (`TASK-0025`)**
- **Compare today with normals and records (`TASK-0026`)**
- **Track water-year precipitation against normal (`TASK-0027`)**

## Milestone 7 (Idea): Horizon: Forecast Verification and Home Sensors (`PRD-0008`, `PRD-0009`; candidate slices live in the PRDs)

## Milestone 7 (Proposed): Hardening (`PRD-0002`, `PRD-0004`, `PRD-0005`, `PRD-0007`, `PRD-0010`; `TASK-0050` to `TASK-0056`)
- **Prefer modelled history over a partial observed day (`TASK-0050`)**
- **Alarm when the history record has gaps (`TASK-0051`)**
- **Upstream platform-cdk: add security response headers to createEdgeRouting (`TASK-0052`)**
- **Enforce a Content Security Policy on the site (`TASK-0053`)**
- **Upstream platform-ci: revalidate named static files on every load (`TASK-0054`)**
- **Serve the PWA manifest, icons and worker without long-lived caching (`TASK-0055`)**
- **Verify install and offline launch on the owner's phone (`TASK-0056`)**

## Milestone 8 (Complete): Forecast Verification (`PRD-0008`; `TASK-0057`, `TASK-0058`, `TASK-0059`)
- **Score temperature forecasts by source and lead time (`TASK-0057`)**
- **Score rain forecasts with a Brier score (`TASK-0058`)**
- **Render the "Who forecasts my house best?" card (`TASK-0059`)**

## Milestone 9 (Refined): Weather UI Identity, Layout and Motion (`PRD-0011`; `SPIKE-0060`, `TASK-0061` to `TASK-0073`)
- **Move theme, units and service status into a profile dropdown (`TASK-0061`)**
- **Tideline identity tokens, type scale and motion tokens (`TASK-0062`)**
- **Front-end performance budget in CI (`TASK-0073`)**
- **A hand-drawn SVG condition icon set with day and night variants (`TASK-0067`)**
- **Living-sky hero background from sun altitude and conditions (`TASK-0063`)**
- **Plain-language "today in a sentence" summary (`TASK-0064`)**
- **Sections, sticky section nav and a two-column desktop grid (`TASK-0065`)**
- **Apply the motion system: reveals, chart draw-on, number tweens and view transitions (`TASK-0068`)**
- **Meteogram upgrade for the next 48 hours, with scrubbing (`TASK-0066`)**
- **Sun-arc and moon-phase visual for the sky card (`TASK-0069`)**
- **Day detail sheet from the 7-day outlook (`TASK-0070`)**
- **Calmer freshness and severity-styled alerts (`TASK-0071`)**
- **Accessibility pass: forced colours, 200% zoom and chart data tables (`TASK-0072`)**

## Milestone 10 (Complete): Data Explorer (`PRD-0016`; `SPIKE-0074`, `TASK-0075` to `TASK-0079`)
- **Spike: Research how to render the collected data (`SPIKE-0074`)**
- **Add the owner-only series and coverage query API (`TASK-0075`)**
- **Add the Data page shell: hash route, lazy chunk, pickers and URL state (`TASK-0076`)**
- **Chart small-multiple time series with a brush, and the coverage matrix (`TASK-0077`)**
- **Add the calendar heatmap and the wind rose views (`TASK-0078`)**
- **Add the raw record viewer and CSV export with the location redactor (`TASK-0079`)**

## Milestone 11 (Complete): Garden and Outdoor Planning (`PRD-0012`; `SPIKE-0080`, `TASK-0081` to `TASK-0085`)
- **Spike: Choose the frost rules, garden sources and planner rules (`SPIKE-0080`)**
- **Add frost risk tonight to the summary (`TASK-0081`)**
- **Compute growing degree days and chill hours to date (`TASK-0082`)**
- **Add soil temperature and the Garden card (`TASK-0083`)**
- **Find “good day for” windows for mowing, painting and kayaking (`TASK-0084`)**
- **Show the “good day for” planner in the outlook (`TASK-0085`)**

## Milestone 12 (Complete): Hyperlocal Rain Nowcast (`PRD-0013`; `SPIKE-0086`, `TASK-0087` to `TASK-0089`)
- **Spike: Choose the rain nowcast method (`SPIKE-0086`)**
- **Compute the two-hour rain nowcast (`TASK-0087`)**
- **Publish the nowcast every 15 minutes (`TASK-0088`)**
- **Show the nowcast strip in the hero (`TASK-0089`)**

## Milestone 13 (Complete): Ambient Weather Backdrops (`PRD-0014`; `SPIKE-0090`, `TASK-0091` to `TASK-0093`)
- **Spike: Choose the backdrop themes, and drop or build Radar glow (`SPIKE-0090`)**
- **Add the backdrop layer, picker and Live sky theme (`TASK-0091`)**
- **Add the Seasons backdrop (`TASK-0092`)**
- **Add the Tideline backdrop (`TASK-0093`)**

## Milestone 14 (Complete): Front-End UX Review Fixes (`PRD-0015`; `SPIKE-0094`, `TASK-0095` to `TASK-0099`)
- **Spike: Review the dashboard against peer apps (`SPIKE-0094`)**
- **Keep chart labels legible at every width (`TASK-0095`)**
- **Meet the 24 px target size (`TASK-0096`)**
- **Say king tide tonight in the tide summary (`TASK-0097`)**
- **Shorten the alert banner (`TASK-0098`)**
- **Summarise the last 30 days (`TASK-0099`)**

## Milestone 15 (Complete): Visible Backdrops (`PRD-0022`; `SPIKE-0100`, `TASK-0101` to `TASK-0105`)
- **Spike: Evaluate the backdrops and choose the fixes (`SPIKE-0100`)**
- **Make every backdrop visible (`TASK-0101`)**
- **Let the backdrop show through the cards (`TASK-0102`)**
- **Give Seasons its own landscape (`TASK-0103`)**
- **Drive Tideline from the sea (`TASK-0104`)**
- **Put stars and falling weather in the Live sky (`TASK-0105`)**

## Milestone 16 (Complete): Collection Fault Tolerance (`PRD-0017`; `SPIKE-0106`, `TASK-0107` to `TASK-0110`)
- **Spike: Retry policy, budgets and the error taxonomy (`SPIKE-0106`)**
- **Retry transient errors in the provider transport (`TASK-0107`)**
- **Classify failures in the ledger and show recovered runs (`TASK-0108`)**
- **Catch up failed providers five minutes after the hour (`TASK-0109`)**
- **Alarm on three failures in a row (`TASK-0110`)**

## Milestone 17 (Complete): Profile Menu Revamp (`PRD-0018`; `SPIKE-0111`, `TASK-0112` to `TASK-0114`)
- **Spike: How other apps lay out account and settings menus (`SPIKE-0111`)**
- **Rebuild the profile menu in groups (`TASK-0112`)**
- **Fit the menu controls and preview the backdrops (`TASK-0113`)**
- **Show the menu as a sheet on phones (`TASK-0114`)**

## Milestone 18 (Complete): Best-Model Forecast (`PRD-0019`; `SPIKE-0116`, `TASK-0117` to `TASK-0120`)
- **Spike: Choose a forecast source per variable from the scores (`SPIKE-0116`)**
- **Count dry hours in rain verification (`TASK-0117`)**
- **Select the best source each night (`TASK-0118`)**
- **Publish the blended forecast (`TASK-0119`)**
- **Say which source each variable uses (`TASK-0120`)**

## Milestone 19 (Complete): Aurora and Stargazing (`PRD-0020`; `SPIKE-0121`, `TASK-0122` to `TASK-0125`)
- **Spike: SWPC Kp, the aurora threshold and the darkness rules (`SPIKE-0121`)**
- **Collect the Kp forecast (`TASK-0122`)**
- **Compute moonrise, moonset and astronomical twilight (`TASK-0123`)**
- **Find tonight's dark, clear window and the aurora watch (`TASK-0124`)**
- **Show aurora and stargazing in the Sky card (`TASK-0125`)**

## Milestone 20 (Complete): Phone Polish (`PRD-0021`; `SPIKE-0126`, `TASK-0127` to `TASK-0129`)
- **Spike: Measure the phone first screen and pass every card (`SPIKE-0126`)**
- **Put the wind beside the conditions on phones (`TASK-0127`)**
- **Tighten the phone hero so the 48-hour headline is on the first screen (`TASK-0128`)**
- **Fix the phone pass findings (`TASK-0129`)**
