# Reference: Weather Providers

Provider adapters live in the `providers` bounded context behind ports (ADR-0014, ADR-0020). Ingestion depends only on the ports and the normalized records.

## Ports (`providers.ports`)

| Port | Methods | Returns |
|---|---|---|
| `ObservationSource` | `latest_observation(station)` | `Observation` |
| `ForecastSource` | `hourly_forecast()`, `daily_forecast()` | `list[ForecastPeriod]` |
| `AlertSource` | `active_alerts(zone)` | `list[Alert]` |

Normalized records (`providers.models`) follow ADR-0022:

- Units are SI: degC, m/s, hPa, mm, m, %, degrees.
- Timestamps are UTC.
- Every record carries a `source` (`nws:K0S9`, `nws:SEW/121,92:hourly`, `nws:alerts`) and a `kind`.
- Missing values are `None`, never `0`.
- `Observation.qc` maps a field to its NWS QC code when a check was applied. `Z` ("no QC") is dropped.

## NWS adapter (`providers.nws`)

`build_nws_adapter(settings)` is the composition entry point. It returns an `NwsAdapter` that implements all three ports. Use it as `async with`.

| Endpoint | Method |
|---|---|
| `/points/{lat},{lon}` | `point()`: pass the coarse public location only (ADR-0021) |
| `/stations/{id}/observations/latest` | `latest_observation()` |
| `/gridpoints/SEW/121,92/forecast/hourly` | `hourly_forecast()` |
| `/gridpoints/SEW/121,92/forecast` | `daily_forecast()` |
| `/alerts/active?zone=` | `active_alerts()` |

- **Identification:** every request sends `User-Agent: local-weather/0.1 (+https://github.com/srmccray/local-weather)` and `Accept: application/geo+json`.
- **Revalidation:** responses with `Last-Modified` are cached per URL. Repeat calls send `If-Modified-Since` and reuse the cached payload on `304`.
- **Wind speed text:** forecast text such as `"5 to 10 mph"` normalizes to the upper bound in m/s. Compass directions become degrees.
- **Unknown units:** an unknown WMO unit raises `ValueError` instead of guessing.
- **Raw grid:** `NwsAdapter.gridpoint()` returns the raw `/gridpoints/SEW/121,92` properties. `forecasts.vintages.nws_vintage` turns them into an hourly vintage (TASK-0012).

## Open-Meteo adapter (`providers.open_meteo`)

`OpenMeteoAdapter.forecast()` makes one request to `https://api.open-meteo.com/v1/forecast` for every model (TASK-0049):

- **Point:** always the town point, `latitude=48.09&longitude=-122.58`. The precise home is never sent (ADR-0021).
- **Models:** `best_match`, `gfs_hrrr` (3 km HRRR), `ecmwf_ifs025`, `gem_hrdps_continental` (2.5 km Canadian HRDPS).
- **Hourly variables:** `temperature_2m`, `dew_point_2m`, `relative_humidity_2m`, `precipitation`, `precipitation_probability`, `wind_speed_10m`, `wind_gusts_10m`, `wind_direction_10m`, `cloud_cover`, with `wind_speed_unit=ms`, `timezone=GMT` and `forecast_days=7`.
- **Terms:** no key is needed. The free tier allows 10,000 calls a day for non-commercial use. This personal site makes about 8.

`forecasts.open_meteo.split_models` splits the per-model columns (`temperature_2m_gfs_hrrr`) into one vintage per model:

- **Model horizon:** an hour belongs to a model only when one of the model's own values is set. Open-Meteo fills `precipitation_probability` from ensemble data past a short-range model's end. On 2026-12-25 HRRR had 168 hours of it against 61 of temperature, so that field alone never extends a model. HRDPS reports no probability at all.
- **Issued time:** Open-Meteo reports no model run, so `issued_at` is the 3-hour collection slot. The store skips a model whose hours hash the same as its latest vintage.

## NOAA CO-OPS adapter (`providers.coops`)

`CoopsAdapter` reads `https://api.tidesandcurrents.noaa.gov/api/prod/datagetter` (TASK-0014):

- **`predictions(station, begin, hours, interval)`:** `interval=hilo` gives highs and lows, and `interval=6` gives 6-minute heights.
- **`water_level(station, hours)`:** the observed 6-minute level over the last `hours`.
- **Every request** carries `datum=MLLW&units=metric&time_zone=gmt&format=json&application=local-weather`. No key is needed. Only public station numbers are sent, never a location.
- **Errors:** CO-OPS answers a bad station or an empty range with `200` and an `error` object. The adapter raises `ValueError`, so the run is ledgered as failed.
- **Limits:** a year of 6-minute predictions is one 3.3 MB response, so the daily 30-day `hilo` fetch and the hourly 24 h fetches are far inside them.

`almanac.tides` parses the strings, makes extremes alternate (a flat double tide keeps its more extreme reading), and joins observed with predicted points by timestamp for `surge_m`.

## Marine adapters (`providers.marine`, `NwsAdapter.marine_forecast`)

- **`NwsAdapter.marine_forecast(zone)`:** `/zones/forecast/{zone}/forecast` for `PZZ133` (Saratoga Passage and Holmes Harbor) and `PZZ134` (Admiralty Inlet). It asks for `application/ld+json`: the same `updated` and `periods` (`number`, `name`, `detailedForecast`) as GeoJSON, but with the zone polygon as WKT, about 270 KB instead of 1.2 MB.
- **`OpenMeteoMarineAdapter.hourly()`:** `https://marine-api.open-meteo.com/v1/marine` at the town point with `hourly=wave_height,wave_period,wave_direction,sea_surface_temperature&forecast_days=2`. The API snaps the point to the 48.125 N 122.542 W sea cell in Saratoga Passage. Open-Meteo warns that coastal accuracy is limited and that it is not for navigation.

## Air quality adapters (`providers.air_quality`)

Both adapters ask about the town point only (TASK-0015):

- **`OpenMeteoAirAdapter.hourly()`:** `https://air-quality-api.open-meteo.com/v1/air-quality` (CAMS, no key) with `hourly=us_aqi,pm2_5,pm10,us_aqi_pm2_5,us_aqi_pm10&past_days=1&forecast_days=2`.
- **`AirNowAdapter.current()`:** `https://www.airnowapi.org/aq/observation/current/ziplatlong/`. This replaces `aq/observation/latLong/current`, which AirNow retired on 2026-10-01; the retired service now answers with a `WebServiceError`. The replacement returns one row per pollutant (`parameterName`, `nowcastAQI`, `aqiCategoryName`, `siteName`, `dateObserved`, `hourObserved`, `localTimeZone`) from the nearest monitor within a fixed 50 miles.

**The AirNow key is a secret.** AirNow only accepts it as the `API_KEY` query parameter, so:

- the archive stores every fetched URL with `API_KEY` (and any `key` or `token`) replaced by `<redacted>`
- a failed fetch's reason, which httpx builds from the full URL, is redacted before it is ledgered
- `httpx` and `httpcore` request logging is held at WARNING

A scenario checks the archive, the logs, the run summary and `/api/v1/freshness` for the key.

`observations.aqi` maps AQI to the EPA bands: 0–50 Good `#00E400`, 51–100 Moderate `#FFFF00`, 101–150 Unhealthy for Sensitive Groups `#FF7E00`, 151–200 Unhealthy `#FF0000`, 201–300 Very Unhealthy `#8F3F97`, and above 300 Hazardous `#7E0023`.

## History adapters (`providers.history`)

Both are keyless (TASK-0016):

- **`Era5Adapter`** reads `https://archive-api.open-meteo.com/v1/archive` at the town point with `models=era5&wind_speed_unit=ms`:
  - `daily(start, end)`: `temperature_2m_max`, `temperature_2m_min`, `precipitation_sum`, `snowfall_sum` (cm, stored as mm) and `wind_speed_10m_max`, in `America/Los_Angeles` local days
  - `hourly(start, end)`: `temperature_2m`, `precipitation`, `wind_speed_10m` and `pressure_msl` in GMT

  The response names the cell used, 48.25, -122.50 (97 m). It is stored as the station, `era5:48.25,-122.50`. `era5_land` was not used: it starts in 1950 and returned no precipitation.
- **`AcisAdapter`** POSTs to `https://data.rcc-acis.org/StnData`, with `daily(sid, start, end, elems)` and `normals(sid)` (`normal: "91"` over the 2020 leap year). Values come in °F and inches, as strings with flags:
  - `M` is missing, and so is `S` (included in a later total)
  - `T` is a trace: 0 mm with `precip_trace` or `snow_trace`
  - an `A` suffix marks an accumulated total and keeps its value

**The fixture transport covers any range.** It answers by cycling the recorded samples day by day, so a test can backfill decades offline with exactly the recorded shapes, units and flags.

## SWPC adapter (`providers.swpc`)

`SwpcAdapter.kp_forecast()` fetches `https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json`: about 80 three-hour periods, a week back and three days ahead (TASK-0122). It is public, with no key, and is sent with the NWS `User-Agent`.

`providers.swpc_normalize.parse_kp_forecast` turns rows into `KpPeriod(start, kp, kind, scale)`:
- `time_tag` has no offset and is read as UTC.
- `kp` is in thirds; 5.67 is "6−" and tagged G2.
- `kind` is `observed`, `estimated` or `predicted`.
- A row off the 3-hour grid, outside 0–9 or with an unknown kind is dropped, never raised. If no row is left, the run fails.

## Fixture mode

With `PROVIDER_MODE=fixtures` (`dev.py up --offline`, tests), each adapter uses its own `FixtureTransport`. Open-Meteo's serves `src/providers/fixtures/open_meteo/forecast.json`, the 4-model response recorded at the town point on 2026-12-25, from `http://localhost/open-meteo`. The NWS adapter's It serves the recorded JSON in `src/providers/fixtures/nws/` from base URL `http://localhost/nws`. Any absolute non-loopback URL is refused by `core.outbound` before a request is built. Unknown stations return `404`; unrecorded alert zones return an empty collection.

| Fixture | Recorded from |
|---|---|
| `points.json` | `/points/48.09,-122.58` (town-level) |
| `observation_K0S9.json` | a K0S9 report with temperature and wind but no gust |
| `observation_KNUW.json` | `/stations/KNUW/observations/latest` |
| `forecast.json`, `forecast_hourly.json` | SEW 121,92 (hourly trimmed to 48 periods) |
| `gridpoints.json` | the raw SEW 121,92 grid, 2026-12-25, trimmed to its first 2 days |
| `alerts_WAZ333.json` | `/alerts/active?zone=WAZ333` during a coastal flood advisory |
| `alerts_active.json` | the multi-zone request `?zone=WAZ333,WAC029,PZZ133,PZZ134,WAZ653`, with the same recording: a Coastal Flood Advisory update (referencing the original), a Coastal Flood Watch and a Special Weather Statement |
| `era5/daily_1940.json`, `era5/hourly_1940-01-01.json` | ERA5 daily for 1940 and hourly for 1940-01-01 to 03 at the town point, cycled for any range |
| `acis/coupeville_1895.json`, `acis/coupeville_normals.json`, `acis/greenbank_cocorahs_2026-12.json` | Coupeville daily data for 1895-11 to 1897-10 (with `M` and `T` flags), its 1991–2020 normals, and December 2026 of the Greenbank gauge |
| `open_meteo/air_quality.json` | 72 hours of CAMS air quality at the town point from 2026-12-24 |
| `airnow/current.json` | the 2026-12-25 11:00 PST AirNow reading: PM2.5 13 (Port Townsend), OZONE 31 (Anacortes), PM10 2 (Everett) |
| `coops/hilo_9447883.json` | a year of Greenbank high/low predictions from 2026-12-25 (1,414 events; TASK-0021) |
| `nws/marine_PZZ133.json`, `nws/marine_PZZ134.json` | the 2026-12-25 12:48 PST zone forecasts (11 periods each), JSON-LD with the WKT polygon dropped |
| `open_meteo/marine.json` | 48 hours of Open-Meteo Marine waves and SST at the town point from 2026-12-25 |
| `swpc/kp_forecast.json` | the SWPC Kp forecast fetched 2026-12-28 (81 periods, 2026-12-22 to 2027-01-01; quiet, Kp at most 3) |
| `coops/predictions_9444900.json`, `coops/water_level_9444900.json` | 24 h of 6-minute Port Townsend predictions and observations ending 2026-12-25 19:36Z |

To re-record, fetch with the same `User-Agent` and `Accept` headers, then pretty-print with `indent=1`. Only ever use town-level coordinates.
