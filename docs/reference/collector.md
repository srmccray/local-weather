# Reference: Hourly Collector

The `collect` job (TASK-0011) runs once an hour from the `local-weather-collect` schedule. It decides which sources are due, fetches them, archives every raw payload, and writes everything to Neon in one transaction (ADR-0018, ADR-0024).

## Sources

| Source | Cadence | Stations | Window |
|---|---|---|---|
| `nws-observations` | 1 h | `K0S9` (Port Townsend airport), `KNUW` (NAS Whidbey), `KPAE` (Everett), `C1035` (CWOP Port Townsend, 5-minute) | trailing 3 h |
| `nws-forecast` | 1 h | the raw gridpoint `/gridpoints/SEW/121,92` (TASK-0012), then its 12-hour `/forecast` narrative (TASK-0019) | the current issuance |
| `nws-alerts` | 1 h | one `/alerts/active` request for `WAZ333` (Island County land), `WAC029` (the county), `PZZ133` (Saratoga Passage and Holmes Harbor), `PZZ134` (Admiralty Inlet) and `WAZ653` (fire weather) (TASK-0013) | the current feed |
| `coops-tides` | 24 h | NOAA CO-OPS high/low predictions for Greenbank `9447883`, 366 days from midnight UTC in one request (TASK-0014; a year since TASK-0021, for the king-tide threshold) | a year |
| `coops-water-level` | 1 h | the last 24 h of 6-minute observed water level and predictions at Port Townsend `9444900`, joined by timestamp (TASK-0014) | 24 h |
| `open-meteo-air` | 1 h | Open-Meteo CAMS air quality at the town point: `us_aqi`, `pm2_5`, `pm10` and their per-pollutant AQIs, yesterday to tomorrow (TASK-0015) | 3 days |
| `nws-marine` | 3 h | NWS zone text for `PZZ133` and `PZZ134`, each zone's periods replaced per fetch. One zone failing keeps the other and reports `partial` (TASK-0024) | 9 h, by the zone's `updated` |
| `open-meteo-marine` | 3 h | Open-Meteo Marine model waves and SST at the town point, 2 days (TASK-0024) | 9 h, by the last fetch |
| `swpc-kp` | 3 h | The SWPC planetary Kp forecast: 3-hour periods, a week back and 3 days ahead (TASK-0122, ADR-0036) | 9 h, by the newest fetch |
| `airnow` | 1 h | **only with `AIRNOW_API_KEY`:** AirNow's nearest monitor per pollutant within 50 miles (`aq/observation/current/ziplatlong/`). Without the key the source does not exist, so it never reads as stale (TASK-0015) | the current hour |
| `open-meteo` | 3 h | one multi-model call at the town point: `best_match`, `gfs_hrrr`, `ecmwf_ifs025`, `gem_hrdps_continental` (TASK-0049) | 7 days |

- **Cadence:** a source is due when it has never succeeded, or when at least its cadence, less 10 minutes of scheduler jitter, has passed since its last successful run (`ingestion.scheduler_policy.due`). Cadence is data, so adding a source needs no infrastructure change.
- **Forecast vintages:** each run fetches the raw gridpoint, expands its interval layers into hourly SI values, and appends one vintage per NWS `updateTime` (ADR-0023). A run that sees an issuance it already has reports `inserted: 0`. The raw payload is archived under `raw/nws-forecast/`, separately from the observation batch. The same run then fetches the 14 twelve-hour `/forecast` periods, replaces `forecast_periods` with them, and archives them under `raw/nws-forecast-periods/`. When only that second request fails, the run keeps the new vintage and the last good narrative, and reports `partial` with a `forecast periods: ...` error. Open-Meteo vintages are issued at the 3-hour slot. A model whose hours hash the same as its latest stored vintage is skipped, and its raw payloads go to `raw/open-meteo/`.
- **Window:** NWS publishes reports up to about 2 hours late, so each run re-requests the last 3 hours. The store's upsert is idempotent, so the overlap only costs a comparison.

## One run

1. Read each source's last successful run from the `ingestion_runs` ledger.
2. Fetch every station concurrently, each with a 20 s timeout. A station that fails is listed in `failed_stations`, and the others still count.
3. While fetching, capture every `200` response into one archive batch, `raw/nws/<yyyy>/<mm>/<dd>/<started>.json.gz`, using the [payload archive](payload-archive.md).
4. Write all observations in one `record_observations` call, which is one transaction and one ledger row. If every station failed, write a `failed` ledger row instead.
5. If observations were written, roll up local yesterday and today (TASK-0025) in the same session. For each local day in `HOME_TZ`, the first of K0S9, KNUW and KPAE with 18 or more hourly samples is used, else the station with the most. Rollups are written to `daily_history` as `nws-observed`, with no ledger row of their own:
   - high and low over every report
   - the mean of the last report in each clock hour (23 hours on the spring DST day, 25 in the autumn)
   - rain as the sum of those reports' `precip_last_hour_mm`
   - the highest gust, else the highest wind

The job returns a summary:

```json
{"job": "collect", "status": "ok", "started_at": "…",
 "sources": [{"source": "nws-observations", "status": "ok", "inserted": 30, "updated": 0, "failed_stations": []}]}
```

`status` is `degraded` when any source is `partial` or `failed`.

## Failures

- **Retries (TASK-0107, ADR-0033).** Every provider adapter's transport is wrapped in `RetryTransport` (`providers/retry.py`):
  - **Retried:** timeouts, connection and protocol errors, `429`, `500`, `502`, `503` and `504`, twice, after about 2 s and then 8 s (±25 % jitter).
  - **`Retry-After`** of 20 s or less is waited for. A longer one fails the request at once.
  - **Not retried:** other `4xx` answers and malformed payloads.
  - **The budget.** All retries in one collector run share a deadline 60 s after it starts, leaving the 90 s Lambda room to write and publish. A retry that would wait past it is not made.
  - **Other jobs.** The alert poller, the nowcast job and the history backfill get their own budget. In `fixtures` mode the waits are skipped.
- **Provider failures:** a timeout, an HTTP error or a malformed payload that is still failing after its retries is reported in the summary and never raised.
- **The catch-up (TASK-0109).** At five past each hour the collector runs again with `catch_up`. It skips any source whose newest ledger run succeeded, and runs any that failed and are otherwise due, so a failed hour is filled five minutes later instead of an hour later. A source caught up at :05 is due again at the next :00, because 55 minutes clears the hourly cadence less its 10-minute jitter. The summary carries `"catch_up": true`.
- **Failure alarms (TASK-0110).** After a run, the collector reads each source's newest ledger rows. At exactly three failures in a row it sends one message to `ALARM_TOPIC_ARN`, `<provider> failed 3 runs in a row (<class>, <status>)`. The first success after three or more sends `<provider> recovered`. A longer outage sends nothing more, and the :05 catch-up counts as a run, so three in a row is about two hours of failure. A message that can't be sent is logged by exception type and never fails the collection. Without `ALARM_TOPIC_ARN`, as locally and in tests, no alarms are sent.
- **The ledger (TASK-0108).** A failed source's row records `error` as the exception's type and any HTTP status (never the message, so no URL, query or key is stored or logged), its `error_class` and `http_status`. After each source, the collector writes the most attempts any of its requests took, and the last HTTP status, onto that source's newest row when it retried or failed with a status.
- **Read models never go backwards:** they are published only when a run wrote rows, so a failed fetch leaves the last good read models and their `generated_at` in place.
- **Database failures:** these raise, so EventBridge Scheduler retries twice and then parks the event in the schedule's dead-letter queue.

## Metrics and alarms

Each run prints one CloudWatch [Embedded Metric Format](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format_Specification.html) line. CloudWatch turns it into metrics in namespace `LocalWeather`, with dimension `FunctionName`, at no cost beyond the log line:

| Metric | Meaning |
|---|---|
| `CollectorRunOk` | `1` when every source is `ok` or `skipped`, otherwise `0` |
| `RowsWritten` | observations inserted plus updated |
| `NewestObservationAgeSeconds` | age of the newest stored observation across all stations; omitted until one exists |
| `HistoryOverdueDays` | history days at least 7 days old (`ERA5_LAG`) with no usable temperature (TASK-0051); omitted when the run published nothing |

Three alarms email the `ApiMonitoring` topic (TASK-0044, TASK-0051):

| Alarm | Fires when | Missing data |
|---|---|---|
| `CollectorNotRunningAlarm` | `CollectorRunOk` sums to less than 1 over 3 h | counts as breaching, because no run is the failure |
| `ObservationsStaleAlarm` | the minimum `NewestObservationAgeSeconds` is over 3 h for 2 consecutive hours | not breaching, because the first alarm covers it |
| `HistoryGapAlarm` | the minimum `HistoryOverdueDays` over 24 h is above 0, so every run that day saw an overdue gap and the daily ERA5 top-up (`local-weather-history`) has stopped | not breaching, because the first alarm covers it |

The age uses the newest observation across all stations, because single stations lag: K0S9 is often about 2 hours behind.

## Freshness

`GET /api/v1/freshness` reports each source's `last_success_at`, `newest_observed_at` and `status`:
- `fresh`: the newest record is younger than the source's window: 3 hours for observations (by `observed_at`) 6 hours for the NWS forecast (by `issued_at`, since NWS can skip a few hourly reissues), and 9 hours for Open-Meteo (three slots)
- `stale`: it is older
- `never`: there is no data yet

## Alerts

Each alert is stored once by its CAP `id`. A later fetch only moves its `last_seen_at`, and `alert_feed` records every fetch, even an empty one. History is kept forever.

An alert is **active** when all of these hold:
- it was in the latest fetch
- its status is `Actual`
- it is not a `Cancel`
- no other alert in that fetch lists it in `references` (an update supersedes it)
- its `ends`, or `expires` when `ends` is null, is still in the future

The active list is ordered for a banner:
1. NWS significance from the event name: Warning, then Watch, then Advisory, then everything else, such as Statements
2. CAP severity
3. onset, with no onset last
4. newest `sent`
5. `id`

An alert that leaves the active set counts as an `updated` row. That way the run republishes `alerts.json` even though nothing was inserted. Freshness for `nws-alerts` uses the latest fetch, so an empty feed still reads as `fresh`.

## Alert poller

A separate `alerts` job runs every 15 minutes (TASK-0033), so a new warning reaches the site within one poll, not one hour. NWS ignores `If-None-Match` on `/alerts/active`, which always answers `200`, so the poller detects change locally:

1. It fetches the feed and computes the digest of its active set, without the database.
2. It compares that digest with the published `alerts.json`. A warm container keeps the last digest in memory; a cold one reads `alerts.json` back through the sink.
3. If the digests are equal, the poll ends with status `unchanged`: no database connection, no archive object, no publish.
4. Otherwise it stores the alerts, ledgers `nws-alerts`, archives the raw payload, publishes `alerts.json` alone, and invalidates only `/data/alerts.json`.

The summary returned by the `alerts` job is:

```json
{"job": "alerts", "status": "published", "started_at": "…", "added": ["urn:oid:…"], "removed": []}
```

The hourly collector still records `nws-alerts` too. Its write keeps alert freshness and history truthful while the feed is quiet, since a quiet poll writes nothing.

## Nowcast job

A `nowcast` job runs every 15 minutes (TASK-0088, ADR-0030):

1. It makes one Open-Meteo request at the town point for `minutely_15` `precipitation` and `snowfall` from `ncep_rrfs_conus` and `gfs_hrrr`. It asks for 9 labels: the first is the current quarter-hour, whose value covers the 15 minutes already past, so 8 slots lie ahead.
2. It archives the raw response under `raw/open-meteo-nowcast/<yyyy>/<mm>/<dd>/<started>.json.gz`.
3. It reads the active alerts back from the published `alerts.json`, skipping any that have ended.
4. It computes the nowcast with `forecasts/nowcast.py` and publishes `nowcast.json` alone, without a CloudFront invalidation. Read models carry `max-age=60`, and one invalidation every 15 minutes would pass the free 1,000 paths a month.

It opens no database connection. A failed fetch, or a response with no slot ahead, publishes nothing. The web hides the strip once `nowcast.json` is 45 minutes old.

`nowcast.json` has the usual envelope (with `sources` empty), and these fields:

| Field | Meaning |
|---|---|
| `kind` | `dry`, `showers` or `rain` ([the rules](../explanation/rain-nowcast.md)) |
| `start`, `end` | rain only: when the run starts, and when it ends, or null past the horizon |
| `intensity`, `precip` | rain only: `light`, `moderate` or `heavy`; `rain` or `snow` |
| `confidence` | `high` or `low` |
| `models` | the models that reported |
| `alert` | dry only: the active Island County flood or winter alert the nowcast defers to |
| `horizon` | the end of the last slot |
| `slots` | 8 × `{start, rate_mmh}`, the consensus rate of each 15-minute slot |

The summary returned by the job is:

```json
{"job": "nowcast", "status": "published", "started_at": "…", "kind": "dry"}
```

Run it locally with `uv run python scripts/dev.py nowcast --offline`.

## History backfill

Long daily history loads separately from the hourly collector (TASK-0016):

| Source | Where from | Range | Kind |
|---|---|---|---|
| `era5` | Open-Meteo ERA5 archive (`models=era5`) at the town point, which lands in the cell at 48.25, -122.50 | 1940-01-01 to today − 7 days (ERA5 lags about 5 days) | `modelled` |
| `acis-coupeville` | ACIS `StnData` for COUPEVILLE 1 S `USC00451783` | 1895-11-01 to 2020-08-31; the station closed | `observed` |
| `cocorahs-greenbank` | ACIS `StnData` element `pcpn` for GREENBANK 0.8 W `US1WAIS0022` | 2011-07-01 to yesterday | `observed` |

The 1991–2020 Coupeville daily normals load once (ACIS `normal: "91"`).

**Resumable and idempotent:**
- Each source loads in chunks of up to 10 calendar years. A chunk's rows and its `backfill_progress.completed_through` commit together, so a rerun resumes the day after the last finished chunk.
- Rows are replaced by `(source, day)`, so rerunning a range changes nothing.

**Hourly ERA5** goes to the raw archive as `raw/era5-hourly/<year>.json.gz` (ADR-0018). The exception is the current chill season. The open-ended daily backfill (no `until`) also stores ERA5 hourly 2 m temperature from the latest November 1 in `hourly_history` (TASK-0082, migration 0012), from the last stored day on. Hours still inside ERA5's lag come back null; they are skipped and fetched again on the next run. It reports as `era5-hourly`, with `rows` counting only new hours. Run it alone with `--source era5-hourly`.

```bash
uv run python scripts/backfill.py                       # everything, to the present; no time box
uv run python scripts/backfill.py --until 1990-12-31    # stop early; rerun to resume
uv run python scripts/backfill.py --source era5 --url "$DATABASE_URL_UNPOOLED" --archive-url s3://<archive bucket>
```

The initial multi-decade load runs from this command. In prod the `history` schedule then invokes the `backfill` job daily, which resumes each source and stops starting chunks after 60 s, inside the function's 90 s timeout. Its summary is:

```json
{"job": "backfill", "status": "ok", "sources": [{"source": "era5", "status": "ok", "rows": 1, "completed_through": "2026-12-18"}]}
```

`status` is `partial` when the budget ran out first, or when a provider answered `429`: Open-Meteo weighs a year of hourly ERA5 as about ten calls, so a long load can reach its per-minute limit. The CLI waits `--pace` seconds (default 6) between hourly years to stay under it. A rate-limited run keeps its progress, so a rerun resumes. Any other provider error makes the status `failed`. A failed source stops at its last good chunk, and the other sources still run.

## Read models

At the end of a run that wrote at least one row, the collector renders three documents and publishes them under `data/` in the site bucket (TASK-0031). The documents are rendered by `ingestion.read_models.render` and published through `ingestion.publish`. Page views read them from the edge, so they never wake the database (ADR-0018). Rendering reuses the run's own session.

Every document is compact JSON with sorted keys. It carries:
- `schema: 1`
- `generated_at`: the run time
- `location`: always the town point, `48.09, -122.58` (ADR-0026)
- `sources`: the `/api/v1/freshness` entries

| File | Contents |
|---|---|
| `now.json` | `primary` and `stations`, the latest observation per station, with the same fields as the API's observations. The primary station is the freshest of K0S9, KNUW and KPAE under 90 minutes old. When none of them is that fresh, it is the freshest station overall, which may be the CWOP station. `station_names` gives display names (`K0S9` Port Townsend, `KNUW` Whidbey NAS, `KPAE` Paine Field). `today` covers the primary station since local midnight in `HOME_TZ` (TASK-0017): `high_c`, `low_c`, `precip_mm` (the sum of reported `precip_last_hour_mm`, null when no hour reported it), `pressure_tendency_hpa` (sea-level pressure now minus the reading nearest 3 h earlier, within ±30 min) and `pressure_trend` (`rising`, `falling`, or `steady` within ±1 hPa). `summary` (TASK-0064) holds at most three `clauses` (`kind`, `at`, `value`, `until`; times UTC) for the next 24 h, most important first, from `forecasts/summary.py`. The kinds rank: `warning`, `coastal_flood`, `rain_start`/`rain_end`, `rain_peak` or `dry`, `gust` (≥ 11.2 m/s), `frost` or `freeze` (≤ 0 °C), `swing` (≥ 8.3 °C) and `king_tide`. `frost` (TASK-0081, ADR-0029) replaces `freeze` when tonight has a frost level. Its `value` is the level, and its `detail` holds `level`, `low_c`, `clear_calm` and `white`. A `frost` block gives tonight in full: `level` (`none`, `light`, `hard` or `killing`), `start`, `low_c`, `clear_calm`, `white`, and `night_start`/`night_end` (local 18:00 to 10:00), from `forecasts/frost.py`. The levels are killing at ≤ 24 °F, hard at ≤ 28 °F, and light at ≤ 32 °F, or at ≤ 36 °F in an hour with sky cover ≤ 30 % and wind ≤ 2.2 m/s. It is `null` without a forecast. An hour is wet at PoP ≥ 40% or ≥ 0.25 mm. `generated_from` names the forecast. The web words the clauses in the owner's units |
| `hourly.json` | `station` (the primary), `observations` (its past 24 h), `forecast` (`source`, `model`, `issued_at` of the latest NWS vintage), `selection` (below) and `hours` (the next 48 forecast hours of the blend, each with `temperature_nws_c` and `precip_probability_nws_pct`, NWS's own values) |
| `daily.json` | `forecast` and `days`: the next 7 America/Los_Angeles days from the same vintage. Each day also has `day_period` and `night_period` (TASK-0019): the NWS 12-hour narrative whose start falls on that local date, as `name`, `short`, `detailed`, `icon` (one of `clear`, `partly`, `cloudy`, `rain`, `showers`, `snow`, `fog`, `wind`, `thunder`) and `pop`, or `null`. They are not `day` and `night`, because `day` is the date. `periods` lists all 14 periods (`number`, `name`, `start`, `end`, `is_daytime`, `temperature_c`, `pop`, `short`, `detailed`, `icon`) |

**The blended forecast (TASK-0119, ADR-0035).** `hourly.json`, `daily.json`, the summary and the frost note use the latest NWS vintage blended with the sources the nightly `verify` job picked (`forecast_selection`, [verification](verification.md#how-the-forecast-source-is-chosen-task-0118-adr-0035)).
- **The rule** (`forecasts/blend.py`, pure). For each NWS hour, a picked variable's value is the chosen source's value for that hour minus the pick's bias. Where the chosen source has no value, the hour keeps NWS's. Every other field is NWS's.
- **NWS kept beside the blend.** Hours carry `temperature_nws_c` and `precip_probability_nws_pct`. Days carry `temperature_min_nws_c`, `temperature_max_nws_c` and `precip_probability_max_nws_pct`, from NWS's own hours, so the browser can switch back.
- **`selection`** (in both files) has one entry per variable: `variable`, `source`, `model`, `bias_c`, `reason` and `fallback`, as stored, plus:
  - `filled_hours`: the hours ahead that kept NWS's value
  - `stale`: `true` when the chosen source's newest vintage is more than 12 h old, so NWS is used until it is fresh again
  
  A variable never picked is NWS, with the reason "not chosen yet". `forecast` still names the NWS vintage the blend is built on.

A run that wrote nothing publishes nothing. The run summary's `published` lists the files written.

| `READ_MODEL_URL` | Sink |
|---|---|
| `s3://<site bucket>/data` (prod, set by WeatherStack) | `S3Sink` puts each file with `Content-Type: application/json` and `Cache-Control: public, max-age=60, must-revalidate`, then creates one `/data/*` invalidation on `DISTRIBUTION_ID` |
| `file://<dir>` | `FileSink` writes the files atomically. `dev.py collect` uses `web/public/data` |
| empty (default) | nothing is published |

A fourth document, `alerts.json` (TASK-0013), holds `digest` and `alerts`: the active set in display order. The digest is a SHA-256 over the sorted `(id, sent, message_type)`, which TASK-0033's poller compares. A fifth document, `tides.json` (TASK-0014), has the `GET /api/v1/tides` shape for the next 7 days: `station`, `extremes`, `king_threshold_m` and `water_level` (`station`, `latest`, `series`). `king_threshold_m` (TASK-0021) is the nearest-rank 98th percentile of the predicted highs in the coming 365 days (null with fewer than 50), and each extreme's `king` marks a high at or above it. A sixth document, `air.json` (TASK-0015), has the `GET /api/v1/air-quality` shape: `current`, `pollutants` and `hourly`. A tenth, `climate.json` (TASK-0026), has the `GET /api/v1/climate/today` shape for local today, plus `month`: this month's days so far from `history.json`, and `water_year` in the `GET /api/v1/climate/water-year` shape (TASK-0027). A ninth, `history.json` (TASK-0025), holds `days`: the last 366 local days, oldest first, in the `GET /api/v1/history/days` shape. Temperature and gust come from `nws-observed`, else `era5`, else `acis-coupeville`. Rain comes from `cocorahs-greenbank`, then `nws-observed`, `era5` and `acis-coupeville`. A rollup with fewer than 18 hourly samples is skipped as if missing, and is used only as a last resort, labelled `kind: "partial"` with `hours` (TASK-0050). `coverage` (TASK-0051) lists the past days with no usable temperature (`missing`), the subset at least 7 days old, which ERA5 should have filled (`overdue`), and ERA5's newest day (`era5_through`). Each day carries the Coupeville normal, `anomaly_c`, `hdd`/`cdd` (65 °F base, °F-days) and the source of each value. An eighth, `marine.json` (TASK-0024), has the `GET /api/v1/marine` shape: `zones`, `hours` (the next 24, `kind: "model"`) and `alerts` (the active alerts for PZZ133 or PZZ134). A seventh, `almanac.json` (TASK-0022), holds `days` (today in `HOME_TZ` and the next 7, each with the `GET /api/v1/almanac` `sun` and `moon`) and `next_phases`. It is computed (NOAA solar equations, Meeus moon phases, and from TASK-0123 the Moon's position from Meeus chapter 47 for moonrise and moonset, `almanac/moon_times.py`), so it needs no provider and is never stale. The web app sets the night theme from its civil dusk and dawn. It also holds `tonight` (TASK-0124, ADR-0036), from `almanac/night_sky.py`. The night is astronomical dusk to dawn, the one in progress or else the coming one, and both parts are `null` when quiet or when there is no darkness:
- **`aurora`.** `{kp_max, from, to, high}`. It is set when a stored `swpc-kp` period at or above 5.67 (Kp 6−, G2) overlaps the night. `from` and `to` are clipped to the night, and `high` means Kp 7.67 or more.
- **`stargazing`.** `{start, end, moon_note}`. This is the longest run of whole hours that are inside the night, not yet past and under 20 % forecast cloud, with the moon down or under 25 % lit. The earliest run wins a tie. `moon_note` is `{kind, at}`:
  - `sets`: the moonset just before the window
  - `rises`: the moonrise just after it
  - `down`: no moon in the window
  - `thin`: a moon under 25 % lit is up. One more document, `verification.json` (TASK-0057), is published by the nightly `verify` job, not the collector. It holds the latest forecast scores ([verification](verification.md)). The web app reads read models with `fetchReadModel(name)` from `web/src/api/readModels.ts`.

`garden.json` (TASK-0082, ADR-0029) is built in `almanac/garden.py` and holds the season so far:

- **`gdd`.** Growing degree days since January 1 by the modified base-50 °F method: the maximum is capped at 86 °F and both values are floored at 50 °F. It holds `base_f`, `cap_f`, `since`, `total_f`, `normal_f`, `days` and `missing`. The source is the merged daily history behind `history.json`, and the normal applies the same formula to the 1991–2020 Coupeville normals. `normal_f` is null when any day lacks a normal.
- **`chill`.** Hours at or below 45 °F since the latest local November 1. It holds `threshold_f`, `since`, `hours`, `estimated` and `through`. ERA5 hourly comes from `hourly_history`, then C1035's hourly means for hours after ERA5's newest. Those station hours are counted in `estimated`.
- **`soil`** (TASK-0083). 6 cm soil temperature from the latest Open-Meteo `best_match` vintage (hourly `soil_temperature_6cm`, stored as `soil_temp_6cm_c` on forecast hours, migration 0013). It holds `depth_cm`, `now_c` (the hour nearest now, within an hour) and `days`, which is 7 local days from today, each with a `mean_c` that is null under 12 forecast hours. It is null without an Open-Meteo vintage.

`planner.json` (TASK-0084, ADR-0029 §5) is built in `forecasts/planner.py` from the same forecast hours as `hourly.json`, and published with it. `ingestion/planner_context.py` supplies the context as plain values, because `forecasts` may not import `almanac` (ADR-0014):

- sunrise to sunset at the town point
- tide turns from `tides.json`
- active alerts for PZZ133/PZZ134, as spans
- the primary station's observed hours with at least 0.25 mm, plus the forecast's own wet hours

`activities` lists mowing, painting and kayaking. Each has `label`, `min_hours`, up to 3 `windows` and `none_because`:

- **`windows`.** Each is a maximal run of consecutive hours keeping every rule, with `start`, exclusive `end`, `hours` and `ends_because`. `ends_because` names the rule the next hour breaks, or is `forecast gap` or null at the end of the forecast.
- **`none_because`.** The rule that fails the most hours when no window fits.

`horizon` is the end of the last forecast hour.

## Local runs

With `PROVIDER_MODE=fixtures`, the collector replays the recorded payloads in `src/providers/fixtures/nws/observations_<station>.json`, so no request leaves the machine (ADR-0020).
