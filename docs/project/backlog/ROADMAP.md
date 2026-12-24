# Delivery Roadmap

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

## Milestone 7 (Idea): Horizon: Forecast Verification and Home Sensors (`PRD-0008`, `PRD-0009`; `TASK-0028`, `SPIKE-0029`, `TASK-0030`)
- **Score forecast accuracy by source and lead time (`TASK-0028`)**
- **Spike: Choose home weather station hardware and ingest protocol (`SPIKE-0029`)**
- **Accept local sensor readings with per-device tokens and source precedence (`TASK-0030`)**
