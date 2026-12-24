# Explanation: Weather Data Sources, Features and Structure for local-weather

Research behind the initial SpecOps backlog (PRD-0001 to PRD-0009). The research was done on 2026-12-24 against the live APIs. It uses only town-level coordinates for Greenbank, WA 98253 (about `48.09, -122.58`). The home address stays private (ADR-0021).

---

## 1. Where Greenbank sits in the data

| Thing | Value | Why it matters |
|---|---|---|
| NWS forecast office / grid | `SEW` (Seattle), gridpoint `121,92` | `api.weather.gov/gridpoints/SEW/121,92/*` gives the narrative, hourly and raw grid forecasts (about 60 layers, including wind gust potential, snow level and heat risk) |
| NWS land zone / county / fire zone | `WAZ333` Island County, `WAC029`, `WAZ653` | Alert queries (`/alerts/active?zone=`) |
| NWS marine zone | `PZZ133` Northern Inland Waters incl. San Juan Islands (the grid cell just offshore) | Marine forecast and small-craft advisories |
| Radar | `KATX`, Camano Island, a few km east | Close to the radar, so low-level coverage is excellent |
| Nearest ASOS/AWOS | `K0S9` Port Townsend (~17 km), `KNUW` Whidbey NAS (~29 km), `KPAE` Everett | Hourly METAR observations through NWS `/stations/{id}/observations` |
| Nearest CWOP (citizen) stations | `C1035` Port Townsend, `C5456` Hansville | Denser, but quality varies; use as secondary sources |
| Tide station | `9447883` Greenbank, Whidbey Island (~2 km); reference `9444900` Port Townsend (observed water level) | Predictions plus observed surge |
| Daily rain gauge (CoCoRaHS) | `US1WAIS0022` GREENBANK 0.8 W, active to today | The best local precipitation record |
| Long climate record (COOP) | `USC00451783` COUPEVILLE 1 S, 1895-2020 | Records and 1991-2020 normals through ACIS |

On the day of this research, NWS had a **Coastal Flood Advisory**, a **Coastal Flood Watch** and a **Special Weather Statement** active for `WAZ333`. King tides and surge are a real, recurring hazard here.

## 2. Data sources (all free; key-less unless noted)

| Source | Use | Cadence to collect | Notes |
|---|---|---|---|
| **NWS API** (`api.weather.gov`) | Observations, forecasts (narrative, hourly, raw grid), alerts, AFD text | Obs hourly; forecasts when `updateTime` changes; alerts every run | Needs a descriptive `User-Agent`; values carry QC flags; respect `Expires` |
| **Open-Meteo** forecast | Multi-model hourly (HRRR `gfs_hrrr`, GFS, ECMWF IFS, `best_match`), 15-min nowcast | Hourly | Free for non-commercial use (~10k calls/day). Good for model spread and the "next rain" nowcast |
| **Open-Meteo archive** (ERA5) | Hourly reanalysis back to 1940 | One-off backfill | Modelled, not observed: label it so |
| **Open-Meteo air quality / marine** | US AQI, PM2.5/PM10; waves and sea-surface temperature | Hourly | Smoke season (Aug-Sep) is the main air-quality risk |
| **NOAA CO-OPS** | Tide predictions (hi/lo and 6-min), observed water level | Predictions daily (30 days ahead); observed hourly | No key |
| **ACIS** (`data.rcc-acis.org`) | Station metadata, daily records, normals | Once, then daily | No key; powers "today vs normal / record" |
| **CoCoRaHS** (through ACIS) | Daily precipitation at Greenbank | Daily | Morning observation day; mind the day boundary |
| **RainViewer** | Radar tile frames (past ~2 h) | Fetched by the browser | Attribution required; NWS/IEM tiles are an alternative |
| **AirNow** (key) | Official AQI reporting area | Hourly | Optional; key in SSM |
| Later: **NOAA SWPC** | Kp index / aurora | Hourly | Aurora is visible from Whidbey a few nights a year |
| Later: **PurpleAir** (paid points) | Hyper-local PM2.5 | Hourly | Several sensors on Whidbey |

## 3. Features, ranked by how often the owner will use them

1. **Now**: temperature, feels-like, sky, wind and gust with direction, humidity and dew point, pressure with 3-hour tendency, today's high/low, rain since midnight. Each value shows its **source and age** (for example "12 min ago, Port Townsend").
2. **Alerts banner**: NWS alerts for Island County and the marine zone, above everything else.
3. **Next 48 hours**: a single chart with temperature/dew point, rain probability and amount, wind/gust, night shading, and a plain-language "next rain" line.
4. **7-day outlook**: range bars on a shared weekly scale, plus the NWS narrative. Model spread can shade the uncertainty later.
5. **Coast**: Greenbank tide curve, next high/low, king-tide and surge flags, marine card.
6. **Sky**: sunrise/sunset, day length and its daily change (a big deal in PNW winters), golden hour, moon phase. The day/night theme switches at the actual local sunset.
7. **Radar loop** around KATX.
8. **Air quality and smoke.**
9. **History and climate**: calendar heatmap, today vs normal and record, **water-year rain** (October 1 reset; central Whidbey sits in the Olympic rain shadow), heating degree days.
10. **Forecast verification**: "who forecasts my house best?", scored from stored forecast vintages. It needs months of data, so collection starts in M3 and scoring comes later.
11. **Home station**: readings from the yard win when fresh; public stations are the fallback.

## 4. Structure (how the code is organized)

The bounded contexts are fixed in `specops.toml` and ADR-0014:

```
providers   -> vendor adapters behind ports; the only code that sees raw payloads
ingestion   -> one scheduled entry point decides which jobs are due; backfill; run ledger
observations-> observed time series (stations, AQ, later sensors), idempotent upsert
forecasts   -> immutable forecast vintages, alerts, marine
almanac     -> tides, sun and moon (pure computation plus CO-OPS)
analytics   -> daily rollups (local-day, DST-safe), normals/records, water year, verification
sensors     -> future home station ingest and source precedence
composition -> FastAPI root, auth BFF, Lambda dispatch (HTTP vs scheduler events)
web         -> React/Vite PWA; zero-dependency SVG charts
infra       -> CDK stack composed from platform-cdk
```

Three data rules carry the most weight:

- **Canonical units and time (ADR-0022):** store SI and UTC, keep provenance and QC on every value, keep missing values `NULL`, and convert only at the edge.
- **Append-only (ADR-0023):** keep raw payloads and forecast vintages, so read models can be rebuilt and forecasts can be verified.
- **Read models over raw data:** `/now`, `/forecast/hourly`, `/history/daily` are queries the edge can cache briefly. The page never calls providers directly.

## 5. What carries over from movie-ranking-v2

| Baseline | Reuse as-is | Adapt |
|---|---|---|
| Python 3.13 / uv / FastAPI / async SQLAlchemy / Alembic (its ADR-0013) | Yes | — |
| Bounded contexts plus external identity (its ADR-0014) | Pattern | New contexts for weather |
| identity-service OIDC plus Stateless Cookie BFF (its ADR-0015/0016) | Yes, including the single-flight refresh fix | Anonymous reads allowed |
| React/TS/Vite plus OpenAPI types, zero-dependency SVG charts (its ADR-0017/0026) | Yes | Maybe one map dependency for radar |
| TMDB behind a port with a fake (its ADR-0021) | Pattern | Many providers, recorded fixtures |
| Local dev with identity sandbox and `--offline` (its ADR-0020) | Yes | Offline mode seeds weather fixtures |
| platform-ci reusable workflows (its ADR-0027) and platform-cdk constructs (its ADR-0028) | From day one, no migration later | Canary `check-db-mode: daily-hour` |
| UX lessons from M8-M16: tokens, portalled drawers, focus traps, motion tiers, `dvh` sheets, theme system | Yes | Day/night theme driven by real sunset |

## 6. Risks and open questions

1. **Database wake cost: decided as composite storage (ADR-0018), validated by SPIKE-0002.** A Neon compute stays up about 5 minutes after each wake. Collecting every 5 minutes would keep it awake all month (~180 CU-hours); hourly costs ~16 CU-hours. The chosen design: the collector publishes static JSON read models to S3/CloudFront, so public page views never touch the database. Raw payloads are archived in S3. Neon (free plan) is woken about once an hour by one batched write, and a 15-minute alert poller writes only when alerts change. Forecast versions are pruned after 30 days (~1.5 GB/yr unpruned vs ~60 MB pruned). RDS (~$14-18/month, always on, VPC or public endpoint) and Aurora Serverless v2 (~15 s resume) were rejected. Aurora DSQL is the fallback.
2. **No scheduling construct in platform-cdk (TASK-0005).** The schedule has to land upstream first (EventBridge Scheduler to the `live` alias).
3. **identity-service client registration (TASK-0007).** This is a change in `srmccray/identity-service` (`config/clients.local-weather.json`), made through that repo's own SpecOps flow.
4. **Privacy.** The repo is public. Precise coordinates are held in SSM only, and a CI guard checks tracked files (TASK-0008).
5. **Provider terms.** Open-Meteo's free tier is for non-commercial use, and RainViewer requires attribution. Both are fine for a personal site; record attribution in the footer.
6. **Sensor choice (a spike in PRD-0009's candidate slices).** Ecowitt (custom-server HTTP upload), Tempest (UDP/REST) or Davis (cloud API). An always-on LAN relay could batch writes, which also helps with risk 1.
