# Data Explorer

The Data Explorer is the owner's view of everything the collector has stored: every station, every daily-history source and every ingestion run, not just the read models the dashboard cards show (PRD-0016, [ADR-0028](../project/adrs/accepted/adr-0028-data-explorer-views-and-query-api.md)). It is read-only and owner-only.

This page grows with each Group Q slice:
- TASK-0075 adds the query API.
- TASK-0076 adds the page (see [Web Frontend](web-frontend.md#data-explorer-task-0076) and the how-to "Use the dashboard").
- TASK-0077 adds the series and coverage views.
- TASK-0078 adds the calendar and the wind rose.
- TASK-0079 adds provenance (the record sheet) and CSV export, behind the location redactor.

## Views (TASK-0077)

The **Series | Calendar | Wind rose | Coverage** switch picks the view, and the URL keeps it as `view=`. Switching to Calendar picks a daily variable (Daily high) if the current one isn't daily, and switching to Wind rose picks wind speed.

### Series

- **Overview.** A thin strip shows the whole range, with every chosen station's mean line. The **brush** over it is the window the panel shows.
  - Drag across the strip to choose a window.
  - Keys on the brush (a slider named "Shown window"): Left and Right move it a tenth of the range; Shift with Left or Right moves its right edge; Home and End jump to the ends.
  - The window is kept in the URL as `b=0.1-1`. The full range clears it.
- **Panel.** The panel shows the brushed window at about one bucket per pixel column (`buckets` follows the panel's width, at most 1,000). Each station is drawn as a min/max band with its mean line. Up to four stations are told apart by colour, dash pattern and a label at the line's end.
  - Hovering, or focusing the panel and pressing Left or Right, reads the time and each station's mean, min and max.
- **Units.** Values follow the owner's units: °F, mph, in, inHg and mi in US units; the API's SI units in Metric, with visibility in km.
- **Table.** "Show as table" lists every bucket in the window.

### Calendar (TASK-0078)

One year of a daily-history variable for the first chosen source, as week columns, Monday first. It reuses the history heatmap's layout (`history/calendar.ts`).

- **Year.** The stepper moves a year at a time, within the source's span. The URL keeps the year as a custom range (`from=1950-01-01&to=1950-12-31`).
- **Colours.**
  - Rain and snow: no rain in the lightest tone, then 4 steps up to the year's wettest day.
  - Everything else: 7 steps from the year's coolest value (blue) to its warmest (red).
  - Days without data are outlined.
- **Table.** "Show as table" lists every day's value.

### Wind rose (TASK-0078)

Hours by direction and speed for the first chosen station, over the range clipped to its last 400 days.

- **Hours, not reports.** The rose counts hours, so a 6-minute station isn't weighted ten times an hourly one. Each UTC hour's reports are averaged first: the direction of the speed-weighted mean vector, and the mean speed.
- **Sectors and bins.** 16 sectors of 22.5° (N covers 348.75° up to 11.25°). 4 speed bins: 0.5–4, 4–8, 8–13 and 13+ m/s, shown in the owner's units.
- **Apart from the sectors.** Calm hours (under 0.5 m/s) and variable hours (wind, but no direction) are counted separately and stated under the rose.
- **Table.** Sector by speed bin, with totals.

### Coverage

- **Grid.** One row per provider and one cell per hour, or per day when the range is longer than 72 hours. Ranges are clipped to their last 31 days.
- **Cells.** Each cell shows the worst status in it by colour *and* glyph (✕ failed, · missed, ◐ late, ↻ recovered), with no glyph for "ran". A dashed outline means no run was expected. **Recovered** (TASK-0108) means a run succeeded after retrying a request, or failed and then succeeded in the same hour on the :05 catch-up; a cell is **failed** only when nothing succeeded in it.
- **Keys.** The grid is a single tab stop. Arrow keys, Home and End move between cells, and each cell announces its provider, time and status.
- **Table.** "Show as table" lists every hour that did not simply run.

### Provenance and export (TASK-0079)

- **Record sheet.** When the window shows raw points (a day or so of 6-minute data), click a point or press Enter on the chart to open its record. The sheet uses the day-sheet style and shows:
  - the stored row in SI units, with its source, observed and fetched times, revision and QC flags
  - the ledger run that ingested it: the `nws-observations` run that started nearest the fetch, within 15 minutes
  - the provider's archived payload for that time, when the archive holds it
- **Buckets don't open.** A bucket summarises many rows, so the view asks you to narrow the window first.
- **Export CSV.** Downloads the raw rows of the current window (variable, stations and range): `time,station,variable,value,unit`, at most 50,000 rows.

Both pass the fail-closed location redactor (`composition/redact.py`; see `docs/project/SECURITY.md` §6). Location keys are dropped, and coordinate URLs show the town point (48.09, -122.58). Anything still near the home position answers `500`, and only the field path is logged.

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

### `GET /wind-rose`

`station`, `from` and `to` (at most 400 days). Returns `hours`, `calm`, `variable`, `bins_ms` (the lower edges of the speed bins) and 16 `sectors`, each with its `sector` name, centre `deg` and `hours` per bin. Computed by `analytics/wind_rose.py`.

### `GET /records`

`station` and `at` (an exact observation time). Returns `source`, `station`, `observed_at`, `kind`, `fetched_at`, `revision`, `qc`, `values` (stored columns), `run` (the ledger run, or `null`) and `archived` (`key`, `url`, `fetched_at` and the redacted `payload`, or `null`). It answers `404` when nothing is stored at that time.

### `GET /export.csv`

`variable`, `station` (1 to 4), `from` and `to`. Returns the raw rows as `text/csv` with `Content-Disposition: attachment`. The same range limits apply as for `/series`, and more than 50,000 rows answers `422`.

### `GET /stations`

Every observation station and daily-history source: its `kind`, `first` and `last` time, row count `n`, and the `variables` it has filled at least once. The explorer's pickers read this.
