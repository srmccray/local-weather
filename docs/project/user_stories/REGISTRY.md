# User Stories Registry

| ID | Title | Status | Persona | Feature | Governing PRD |
|---|---|---|---|---|---|
| `US-0001` | Start a governed workspace with one command | Accepted | Dev | FEAT-COMP-01 | `PRD-0001` |
| `US-0003` | Scaffold React, TypeScript and Vite web shell with tokens, generated API types and Playwright axe harness | Accepted | Quinn | FEAT-WEB-03 | `PRD-0001` |
| `US-0004` | Deliver dev.py up and doctor with offline recorded-fixture provider mode | Accepted | Dev | FEAT-CORE-04 | `PRD-0001` |
| `US-0005` | Upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases | Accepted | Dev | FEAT-INFR-05 | `PRD-0002` |
| `US-0006` | Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com | Accepted | Wren | FEAT-INFR-06 | `PRD-0002` |
| `US-0007` | Sign in as the owner through identity-service | Accepted | Wren | FEAT-COMP-07 | `PRD-0003` |
| `US-0008` | Hold home location in SSM and expose only a coarse public location | Accepted | Wren | FEAT-CORE-08 | `PRD-0003` |
| `US-0009` | Add the NWS provider adapter behind WeatherSourcePort with recorded fixtures | Accepted | Wren | FEAT-PROV-09 | `PRD-0004` |
| `US-0010` | Create the observation time-series store with idempotent ingest and a run ledger | Accepted | Wren | FEAT-OBSE-10 | `PRD-0004` |
| `US-0011` | Run the scheduled collector for nearby station observations and surface data freshness | Accepted | Wren | FEAT-INGE-11 | `PRD-0004` |
| `US-0012` | Append forecast vintages from NWS and Open-Meteo models | Accepted | Wren | FEAT-FORE-12 | `PRD-0004` |
| `US-0013` | Ingest NWS alerts for Island County and Admiralty Inlet with history | Accepted | Wren | FEAT-FORE-13 | `PRD-0004` |
| `US-0014` | Ingest Greenbank tide predictions and Port Townsend water levels | Accepted | Wren | FEAT-ALMA-14 | `PRD-0006` |
| `US-0015` | Ingest air quality and wildfire smoke indicators | Accepted | Wren | FEAT-OBSE-15 | `PRD-0004` |
| `US-0016` | Backfill history from ERA5, ACIS Coupeville records and the Greenbank CoCoRaHS gauge | Accepted | Wren | FEAT-INGE-16 | `PRD-0007` |
| `US-0017` | Serve the Now read model and render the current-conditions hero | Accepted | Wren | FEAT-WEB-17 | `PRD-0005` |
| `US-0018` | Render the next-48-hours chart with temperature, rain and wind | Accepted | Quinn | FEAT-WEB-18 | `PRD-0005` |
| `US-0019` | Render the 7-day outlook with NWS narrative and an alert banner | Accepted | Wren | FEAT-WEB-19 | `PRD-0005` |
| `US-0020` | Make the dashboard an installable PWA with offline last-known snapshot | Accepted | Quinn | FEAT-WEB-20 | `PRD-0005` |
| `US-0021` | Render the tide curve with king-tide and coastal-flood flags | Accepted | Wren | FEAT-WEB-21 | `PRD-0006` |
| `US-0022` | Compute sun, moon, daylight and golden hour locally | Accepted | Wren | FEAT-ALMA-22 | `PRD-0006` |
| `US-0023` | Add an animated radar loop centred on Whidbey Island | Accepted | Wren | FEAT-WEB-23 | `PRD-0006` |
| `US-0024` | Add marine conditions for Saratoga Passage and Admiralty Inlet | Accepted | Wren | FEAT-FORE-24 | `PRD-0006` |
| `US-0025` | Roll up daily summaries and render a calendar heatmap | Accepted | Wren | FEAT-ANAL-25 | `PRD-0007` |
| `US-0026` | Compare today with normals and records | Accepted | Wren | FEAT-ANAL-26 | `PRD-0007` |
| `US-0027` | Track water-year precipitation against normal | Accepted | Wren | FEAT-ANAL-27 | `PRD-0007` |
| `US-0031` | Publish dashboard read models as static JSON to S3 behind CloudFront after each collection | Accepted | Wren | FEAT-INGE-31 | `PRD-0004` |
| `US-0032` | Archive raw provider payloads to S3 and replay them to rebuild the database | Accepted | Wren | FEAT-INGE-32 | `PRD-0004` |
| `US-0033` | Poll NWS alerts every 15 minutes without waking the database | Accepted | Wren | FEAT-FORE-33 | `PRD-0004` |
| `US-0034` | Prune forecast versions to verification lead times after 30 days | Accepted | Wren | FEAT-FORE-34 | `PRD-0004` |
| `US-0035` | Register the weather app with the shared identity service | Accepted | Wren | FEAT-COMP-35 | `PRD-0003` |
| `US-0036` | Upstream platform-cdk: gate the CloudFront distribution behind a signed site-session cookie | Accepted | Wren | FEAT-PRIV-01 | `PRD-0010` |
| `US-0037` | Upstream platform-ci: smoke-check and canary support for sign-in-gated sites | Accepted | Dev | FEAT-PRIV-02 | `PRD-0010` |
| `US-0038` | Mint a site-session cookie at sign-in that the edge can verify | Accepted | Wren | FEAT-PRIV-03 | `PRD-0010` |
| `US-0039` | Require a signed-in owner on every API route except sign-in and health | Accepted | Wren | FEAT-PRIV-04 | `PRD-0010` |
| `US-0040` | Gate the web app on the session instead of rendering anonymously | Accepted | Wren | FEAT-PRIV-05 | `PRD-0010` |
| `US-0041` | Put weather.stephenmccray.com behind the sign-in gate | Accepted | Wren | FEAT-PRIV-06 | `PRD-0010` |
| `US-0042` | Check the street address in the CI location-leak step | Accepted | Dev | FEAT-PRIV-07 | `PRD-0003` |
| `US-0043` | Provision the raw archive bucket and the collector's AWS permissions | Accepted | Wren | FEAT-INGE-43 | `PRD-0004` |
| `US-0044` | Alarm when collection fails or a source goes stale | Accepted | Wren | FEAT-INGE-44 | `PRD-0004` |
| `US-0045` | Slim the Lambda image so cold starts fit the collector and sign-in budgets | Accepted | Wren | FEAT-HOST-45 | `PRD-0002` |
| `US-0050` | Prefer modelled history over a partial observed day | Accepted | Wren | FEAT-ALMA-50 | `PRD-0007` |
| `US-0051` | Alarm when the history record has gaps | Accepted | Wren | FEAT-INGE-51 | `PRD-0004` |
| `US-0052` | Upstream platform-cdk: security response headers on the edge | Accepted | Wren | FEAT-PRIV-08 | `PRD-0010` |
| `US-0053` | Enforce a Content Security Policy on the site | Accepted | Wren | FEAT-PRIV-09 | `PRD-0010` |
| `US-0054` | Upstream platform-ci: revalidate named static files | Accepted | Dev | FEAT-HOST-54 | `PRD-0002` |
| `US-0055` | Serve the PWA manifest, icons and worker without long-lived caching | Accepted | Quinn | FEAT-WEB-55 | `PRD-0005` |
| `US-0057` | Score temperature forecasts by source and lead time | Accepted | Wren | FEAT-ANAL-57 | `PRD-0008` |
| `US-0058` | Score rain forecasts with a Brier score | Accepted | Wren | FEAT-ANAL-58 | `PRD-0008` |
| `US-0059` | Render the "Who forecasts my house best?" card | Accepted | Wren | FEAT-WEB-59 | `PRD-0008` |
| `US-0061` | Move theme, units and service status into a profile dropdown | Accepted | Wren | FEAT-WEB-61 | `PRD-0011` |
| `US-0062` | Tideline identity tokens, type scale and motion tokens | Accepted | Quinn | FEAT-WEB-62 | `PRD-0011` |
| `US-0063` | Living-sky hero background from sun altitude and conditions | Accepted | Wren | FEAT-WEB-63 | `PRD-0011` |
| `US-0064` | Plain-language "today in a sentence" summary | Accepted | Wren | FEAT-WEB-64 | `PRD-0011` |
| `US-0065` | Sections, sticky section nav and a two-column desktop grid | Accepted | Wren | FEAT-WEB-65 | `PRD-0011` |
| `US-0066` | Meteogram upgrade for the next 48 hours, with scrubbing | Accepted | Wren | FEAT-WEB-66 | `PRD-0011` |
| `US-0067` | A hand-drawn SVG condition icon set with day and night variants | Accepted | Wren | FEAT-WEB-67 | `PRD-0011` |
| `US-0068` | Apply the motion system: reveals, chart draw-on, number tweens and view transitions | Accepted | Wren | FEAT-WEB-68 | `PRD-0011` |
| `US-0069` | Sun-arc and moon-phase visual for the sky card | Accepted | Wren | FEAT-WEB-69 | `PRD-0011` |
| `US-0070` | Day detail sheet from the 7-day outlook | Accepted | Wren | FEAT-WEB-70 | `PRD-0011` |
| `US-0071` | Calmer freshness and severity-styled alerts | Accepted | Wren | FEAT-WEB-71 | `PRD-0011` |
| `US-0072` | Accessibility pass: forced colours, 200% zoom and chart data tables | Accepted | Quinn | FEAT-WEB-72 | `PRD-0011` |
| `US-0073` | Front-end performance budget in CI | Accepted | Wren | FEAT-WEB-73 | `PRD-0011` |
| `US-0075` | Query any stored series and the run coverage | Accepted | Dev | FEAT-WEB-75 | `PRD-0016` |
| `US-0076` | Open the Data page from the profile menu | Accepted | Wren | FEAT-WEB-76 | `PRD-0016` |
| `US-0077` | Chart a variable across stations, and see the gaps | Accepted | Wren | FEAT-WEB-77 | `PRD-0016` |
| `US-0078` | See a year as a calendar, and the wind as a rose | Accepted | Wren | FEAT-WEB-78 | `PRD-0016` |
| `US-0079` | Inspect any stored record, and export what is on screen | Accepted | Wren | FEAT-WEB-79 | `PRD-0016` |
| `US-0081` | Know whether tonight will frost | Accepted | Wren | FEAT-FORECASTS-81 | `PRD-0012` |
| `US-0082` | See the growing season so far | Accepted | Wren | FEAT-ALMANAC-82 | `PRD-0012` |
| `US-0083` | Check the soil before planting | Accepted | Wren | FEAT-WEB-83 | `PRD-0012` |
| `US-0084` | Find the next window for an outdoor job | Accepted | Wren | FEAT-FORECASTS-84 | `PRD-0012` |
| `US-0085` | See the next good day for each activity | Accepted | Wren | FEAT-WEB-85 | `PRD-0012` |
| `US-0087` | Know whether rain is about to start | Accepted | Wren | FEAT-FORECASTS-87 | `PRD-0013` |
| `US-0088` | Get a nowcast that stays current | Accepted | Wren | FEAT-INGESTION-88 | `PRD-0013` |
| `US-0089` | Glance at the next two hours of rain | Accepted | Wren | FEAT-WEB-89 | `PRD-0013` |
| `US-0091` | Choose a backdrop that stays chosen | Accepted | Wren | FEAT-WEB-91 | `PRD-0014` |
| `US-0092` | See the season in the page | Accepted | Quinn | FEAT-WEB-92 | `PRD-0014` |
| `US-0093` | See the tide behind the page | Accepted | Quinn | FEAT-WEB-93 | `PRD-0014` |
| `US-0095` | Keep chart labels legible at every width | Accepted | Quinn | FEAT-WEB-95 | `PRD-0015` |
| `US-0096` | Meet the 24 px target size | Accepted | Wren | FEAT-WEB-96 | `PRD-0015` |
| `US-0097` | Say king tide tonight in the tide summary | Accepted | Wren | FEAT-WEB-97 | `PRD-0015` |
| `US-0098` | Shorten the alert banner | Accepted | Wren | FEAT-WEB-98 | `PRD-0015` |
| `US-0099` | Summarise the last 30 days | Accepted | Quinn | FEAT-WEB-99 | `PRD-0015` |
| `US-0101` | See the backdrop I chose | Accepted | Quinn | FEAT-WEB-101 | `PRD-0022` |
| `US-0102` | See the backdrop through the cards | Accepted | Quinn | FEAT-WEB-102 | `PRD-0022` |
| `US-0103` | See the season as a landscape | Accepted | Quinn | FEAT-WEB-103 | `PRD-0022` |
| `US-0104` | See the sea state in the waves | Accepted | Wren | FEAT-WEB-104 | `PRD-0022` |
| `US-0105` | See stars and falling weather in the sky | Accepted | Wren | FEAT-WEB-105 | `PRD-0022` |
| `US-0107` | Ride out a provider's bad minute | Accepted | Dev | FEAT-PROV-107 | `PRD-0017` |
| `US-0108` | See why a run failed | Accepted | Dev | FEAT-INGE-108 | `PRD-0017` |
| `US-0109` | Get a failed provider back within minutes | Accepted | Wren | FEAT-INGE-109 | `PRD-0017` |
| `US-0110` | Hear when one provider keeps failing | Accepted | Dev | FEAT-INGE-110 | `PRD-0017` |
| `US-0112` | Find each setting in its group | Accepted | Quinn | FEAT-WEB-112 | `PRD-0018` |
| `US-0113` | Change a setting without squinting | Accepted | Wren | FEAT-WEB-113 | `PRD-0018` |
| `US-0114` | Use the menu as a sheet on my phone | Accepted | Wren | FEAT-WEB-114 | `PRD-0018` |
| `US-0117` | Trust the rain scores | Accepted | Dev | FEAT-ANAL-117 | `PRD-0019` |
| `US-0118` | Let the best source win | Accepted | Wren | FEAT-ANAL-118 | `PRD-0019` |
| `US-0119` | See the chosen forecast | Accepted | Wren | FEAT-FORE-119 | `PRD-0019` |
| `US-0120` | Know where the forecast comes from | Accepted | Wren | FEAT-WEB-120 | `PRD-0019` |
| `US-0122` | Have the Kp forecast collected | Accepted | Dev | FEAT-INGE-122 | `PRD-0020` |
| `US-0123` | Know when the moon is up | Accepted | Wren | FEAT-ALMA-123 | `PRD-0020` |
| `US-0124` | Find tonight's dark, clear window | Accepted | Wren | FEAT-ALMA-124 | `PRD-0020` |
| `US-0125` | See tonight's sky at a glance | Accepted | Wren | FEAT-WEB-125 | `PRD-0020` |
| `US-0127` | See the wind beside the conditions | Accepted | Wren | FEAT-WEB-127 | `PRD-0021` |
| `US-0128` | See the next 48 hours on the first screen | Accepted | Wren | FEAT-WEB-128 | `PRD-0021` |
| `US-0129` | Read every card cleanly on a phone | Accepted | Wren | FEAT-WEB-129 | `PRD-0021` |
