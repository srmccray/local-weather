# Reference: Observation Store

The `observations` bounded context holds station observations and the ingestion run ledger (ADR-0018, ADR-0022, TASK-0010).

## Schema (Alembic `0001` to `0010`)

| Table | Key | Columns |
|---|---|---|
| `observations` | `(source, station, observed_at)` | SI values (`temperature_c`, `dewpoint_c`, `humidity_pct`, `wind_speed_ms`, `wind_gust_ms`, `wind_dir_deg`, `pressure_hpa`, `sea_level_pressure_hpa`, `visibility_m`, `precip_last_hour_mm`), `description`, `qc` (JSON field → NWS QC code), `kind`, `fetched_at`, `revision` |
| `forecast_vintages` | `id`, unique `(source, model, issued_at)` | `fetched_at`. One row per forecast issuance; append-only (ADR-0023, TASK-0012) |
| `forecast_hours` | `(vintage_id, valid_at)` | `temperature_c`, `dewpoint_c`, `humidity_pct`, `wind_speed_ms`, `wind_gust_ms`, `wind_dir_deg`, `precip_probability_pct`, `precip_mm` (this hour's share of the interval total), `sky_cover_pct`. One wide row per valid hour, about 10× smaller than one row per variable |
| `alerts` | `id` (CAP id) | `event`, `status`, `message_type`, `severity`, `urgency`, `certainty`, `headline`, `description`, `instruction`, `area`, `zones` and `references` (JSON), `sent`, `effective`, `onset`, `expires`, `ends`, `first_seen_at`, `last_seen_at` (indexed). Content never changes per id (TASK-0013) |
| `alert_feed` | `id` (always 1) | `last_fetch_at`: the latest alert fetch, even an empty one |
| `forecast_periods` | `number` (1 to 14, in start order) | `name`, `start`, `end`, `is_daytime`, `temperature_c`, `precip_probability_pct`, `wind_speed_ms`, `wind_dir_deg`, `short_forecast`, `detailed_forecast`, `issued_at`. Only the latest NWS 12-hour narrative: each fetch replaces every row in one transaction (TASK-0019) |
| `marine_periods` | `zone`, `number` | `name`, `text`, `issued_at`. Each `nws-marine` fetch replaces one zone's rows in one transaction (TASK-0024) |
| `marine_hours` | `time` | `wave_height_m`, `wave_period_s`, `wave_dir_deg`, `sst_c`. Open-Meteo Marine; each run overwrites the hours it covers (TASK-0024) |
| `kp_forecast` | `start` | `kp`, `kind`, `scale`, `fetched_at`. The SWPC Kp forecast by 3-hour UTC period; each `swpc-kp` fetch upserts the periods it carries (TASK-0122, migration `0016`) |
| `air_quality` | `source`, `time`, `parameter` | `aqi`, `concentration` (µg/m³, CAMS only), `site` (AirNow monitor). `parameter` is `overall`, `PM2.5`, `PM10` or `OZONE`. A later CAMS run overwrites its hours; kept forever, about 170 rows a day (TASK-0015) |
| `daily_history` | `source`, `day` (local date) | `station` (the ERA5 cell, or the ACIS id), `kind` (`modelled` or `observed`), `tmax_c`, `tmin_c`, `precip_mm`, `snow_mm`, `wind_max_ms`, `flags` (comma-separated), and, for the `nws-observed` rollups only (TASK-0025, migration `0010`), `tmean_c` and `hours` (hourly samples). Indexed by `day` (TASK-0016) |
| `daily_normals` | `station`, `month`, `day` | the 1991–2020 `tmax_c`, `tmin_c` and `precip_mm`, including Feb 29 (TASK-0016) |
| `backfill_progress` | `source` | `completed_through`: the last day a finished chunk loaded (TASK-0016) |
| `tide_extremes` | `station`, `time` | `kind` (`high` or `low`), `height_m` above MLLW. Each daily fetch rewrites its 30 days in place (TASK-0014) |
| `water_levels` | `station`, `time` | `observed_m`, `predicted_m`, 6-minute for 30 days, then top-of-hour only (TASK-0014) |
| `ingestion_runs` | `id` | `provider`, `started_at`, `finished_at`, `rows_inserted`, `rows_updated`, `status` (`succeeded` / `failed`), `error` (the exception's type and any HTTP status, never its message), `error_class` (`transient`, `rate_limited`, `client`, `parse` or `unknown`; failed runs only), `http_status`, `attempts` (the most any request in the run took; default 1). Migration 0014, TASK-0108 |

Timestamps are stored as UTC `timestamptz` on Postgres and as naive UTC on SQLite, and always read back timezone-aware. Migrations ship inside the package (`observations:migrations`).

```bash
uv run python scripts/migrate.py            # DATABASE_URL, or --url
uv run python scripts/seed.py --week        # 7 days of fixture-derived hourly rows (dev only)
```

`dev.py up` always migrates first. `--seed-week` also runs the seed.

The almanac (sun, moon and day length, TASK-0022) has no table: it is computed on request and when the read models are published.

## Ingest semantics (`ObservationStore.record_observations`)

- **One transaction per call:** reads the existing rows for the batch's keys, applies the plan from `observations.aggregate.plan_ingest`, and appends one `ingestion_runs` row. A failure rolls back and records a `failed` run with the error.
- **Idempotent:** re-ingesting identical records writes nothing and records `0 inserted, 0 updated`.
- **Greatest wins:** for each key, the record with the latest `fetched_at` (ties broken by a canonical value order) is kept. Batch order never changes the stored values.
- **Corrections:** a newer record with different values (for example an NWS QC update) overwrites in place and bumps `revision`. A newer record with identical values only refreshes `fetched_at` ("touched"; not counted as updated).
- **Missing values** stay `NULL`, never `0`.

The SQL adapter is the only code that touches the database. SPIKE-0002 findings, or a DSQL fallback, change only `observations.store`.

## Forecast retention

The daily `prune` job (`ForecastStore.prune`, TASK-0034) keeps the forecast store small enough for Neon's free tier. The rules are pure, in `forecasts.retention`:

- **Inside the window:** a vintage issued in the last 30 days keeps every hour.
- **Outside the window:** an older vintage keeps only hours whose lead time is one forecast verification scores: 6, 12, 24, 48, 72, 120 or 168 h. The lead time is `valid_at - issued_at`, rounded to the hour with half-hours rounding up.
- **Empty vintages:** a vintage left with no hours is deleted. Rows inside the window are never changed.

The same job thins `water_levels` (TASK-0014): points older than 30 days keep only the top of each hour, reported as `water_levels_thinned`.

Pruning is idempotent. A second run at the same time deletes nothing.

```bash
uv run python -c "from composition.jobs import run_job; from core.settings import Settings; print(run_job(Settings(), {'job': 'prune'}))"
```

The owner can check storage with `GET /api/v1/admin/storage`. It returns the rows per table, `pg_total_relation_size` per table on Postgres (`null` on SQLite), and the forecast hours inside and outside the window.

