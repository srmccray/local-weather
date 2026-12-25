# Reference: Observation Store

The `observations` bounded context holds station observations and the ingestion run ledger (ADR-0018, ADR-0022, TASK-0010).

## Schema (Alembic `0001`, `0002`)

| Table | Key | Columns |
|---|---|---|
| `observations` | `(source, station, observed_at)` | SI values (`temperature_c`, `dewpoint_c`, `humidity_pct`, `wind_speed_ms`, `wind_gust_ms`, `wind_dir_deg`, `pressure_hpa`, `sea_level_pressure_hpa`, `visibility_m`, `precip_last_hour_mm`), `description`, `qc` (JSON field → NWS QC code), `kind`, `fetched_at`, `revision` |
| `forecast_vintages` | `id`, unique `(source, model, issued_at)` | `fetched_at`. One row per forecast issuance; append-only (ADR-0023, TASK-0012) |
| `forecast_hours` | `(vintage_id, valid_at)` | `temperature_c`, `dewpoint_c`, `humidity_pct`, `wind_speed_ms`, `wind_gust_ms`, `wind_dir_deg`, `precip_probability_pct`, `precip_mm` (this hour's share of the interval total), `sky_cover_pct`. One wide row per valid hour, about 10× smaller than one row per variable |
| `ingestion_runs` | `id` | `provider`, `started_at`, `finished_at`, `rows_inserted`, `rows_updated`, `status` (`succeeded` / `failed`), `error` |

Timestamps are stored as UTC `timestamptz` on Postgres and as naive UTC on SQLite, and always read back timezone-aware. Migrations ship inside the package (`observations:migrations`).

```bash
uv run python scripts/migrate.py            # DATABASE_URL, or --url
uv run python scripts/seed.py --week        # 7 days of fixture-derived hourly rows (dev only)
```

`dev.py up` always migrates first. `--seed-week` also runs the seed.

## Ingest semantics (`ObservationStore.record_observations`)

- **One transaction per call:** reads the existing rows for the batch's keys, applies the plan from `observations.aggregate.plan_ingest`, and appends one `ingestion_runs` row. A failure rolls back and records a `failed` run with the error.
- **Idempotent:** re-ingesting identical records writes nothing and records `0 inserted, 0 updated`.
- **Greatest wins:** for each key, the record with the latest `fetched_at` (ties broken by a canonical value order) is kept. Batch order never changes the stored values.
- **Corrections:** a newer record with different values (for example an NWS QC update) overwrites in place and bumps `revision`. A newer record with identical values only refreshes `fetched_at` ("touched"; not counted as updated).
- **Missing values** stay `NULL`, never `0`.

The SQL adapter is the only code that touches the database. SPIKE-0002 findings, or a DSQL fallback, change only `observations.store`.
