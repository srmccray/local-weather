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
- **Raw grid:** the raw `/gridpoints` grid comes with forecast vintages (TASK-0012).

## Fixture mode

With `PROVIDER_MODE=fixtures` (`dev.py up --offline`, tests), the adapter uses `FixtureTransport`. It serves the recorded JSON in `src/providers/fixtures/nws/` from base URL `http://localhost/nws`. Any absolute non-loopback URL is refused by `core.outbound` before a request is built. Unknown stations return `404`; unrecorded alert zones return an empty collection.

| Fixture | Recorded from |
|---|---|
| `points.json` | `/points/48.09,-122.58` (town-level) |
| `observation_K0S9.json` | a K0S9 report with temperature and wind but no gust |
| `observation_KNUW.json` | `/stations/KNUW/observations/latest` |
| `forecast.json`, `forecast_hourly.json` | SEW 121,92 (hourly trimmed to 48 periods) |
| `alerts_WAZ333.json` | `/alerts/active?zone=WAZ333` during a coastal flood advisory |

To re-record, fetch with the same `User-Agent` and `Accept` headers, then pretty-print with `indent=1`. Only ever use town-level coordinates.
