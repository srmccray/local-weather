# Data Explorer

The Data Explorer is the owner's view of everything the collector has stored: every station, every daily-history source and every ingestion run, not just the read models the dashboard cards show (PRD-0016, [ADR-0028](../project/adrs/accepted/adr-0028-data-explorer-views-and-query-api.md)). It is read-only and owner-only.

This page grows with each Group Q slice:
- TASK-0075 adds the query API.
- TASK-0076 adds the page (see [Web Frontend](web-frontend.md#data-explorer-task-0076) and the how-to "Use the dashboard").

## Query API (TASK-0075)

All three routes are under `/api/v1`, need the owner session ([Owner Sign-In](owner-sign-in.md)), and answer `Cache-Control: private, max-age=60`.

### `GET /series`

| Parameter | Meaning |
|---|---|
| `variable` | An allowed variable (see below); anything else is `422` |
| `station` | Repeat for up to 4. A station id (`KPAE`, `C1035`) for observations, or a history source (`era5`, `acis-coupeville`, `cocorahs-greenbank`, `nws-observed`) for `daily.*` |
| `from`, `to` | ISO-8601. Naive times are UTC. Observation ranges are at most 400 days; daily ranges are unlimited |
| `buckets` | 1 to 1,000, default 300: about one per pixel column of the chart |

**Variables:**
- Observations: `temperature_c`, `dewpoint_c`, `humidity_pct`, `wind_speed_ms`, `wind_gust_ms`, `wind_dir_deg`, `pressure_hpa`, `sea_level_pressure_hpa`, `visibility_m` and `precip_last_hour_mm`.
- Daily history: `daily.tmax_c`, `daily.tmin_c`, `daily.tmean_c`, `daily.precip_mm`, `daily.snow_mm` and `daily.wind_max_ms`.

The response repeats the request with the variable's `unit` and `kind` (`observations` or `daily`). Each station has `n` (rows in range) and then either `points` or `buckets`:

- **`points`** (`t`, `v`) when `n <= buckets`: the stored values themselves.
- **`buckets`** otherwise. The range is cut into `buckets` equal slices. Each slice that holds rows reports its start `t`, its `min`, `max` and `first` and `last` value, its `mean` (4 decimals) and `n`. These are M4 buckets: drawing a min/max band per slice gives the same picture as drawing every row. Empty slices are left out, so a gap in the data stays a gap in the chart.

Bucketing runs in `analytics/series.py` over a narrow `(time, value)` select. The same code runs on SQLite in tests and Postgres in prod.

### `GET /coverage`

`from` and `to` cover at most 31 days. Each provider in the run ledger, plus every scheduled provider (`ingestion/scheduler_policy.py`), is listed with its `cadence_h` and its hour cells. Only hours with a run or a miss are listed:

- **`counts`**: runs that started that UTC hour, by ledger status (`succeeded`, `failed`).
- **`late`**: runs that came more than 1.5 cadences after the provider's previous run.
- **`missed`**: a run was due in that hour and none started. A run is due one cadence after the previous run, plus 10 minutes of scheduler jitter, and again every cadence after that.

Providers with no schedule, such as replays and backfills, get counts only.

### `GET /stations`

Every observation station and daily-history source: its `kind`, `first` and `last` time, row count `n`, and the `variables` it has filled at least once. The explorer's pickers read this.
