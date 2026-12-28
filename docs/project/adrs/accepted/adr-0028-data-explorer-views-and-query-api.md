# ADR-0028: Data Explorer Views and Query API

## Status
Accepted

## Date
2026-12-27

## Context
PRD-0016 gives the owner a page for the data behind the dashboard: every station, provider run and stored record. [SPIKE-0074](../../backlog/complete/0074-spike-research-how-to-render-the-collected-data.md) sized the store and surveyed the patterns. ADR-0016 forbids new UI dependencies. ADR-0021 forbids the precise home position in any view or export. TASK-0073's budget caps the dashboard's entry bundle.

## Decision
1. **Fixed views, hand-made SVG.** The explorer has five views and no general query builder:
   - small-multiple time series, one panel per variable and up to 4 stations
   - an overview strip with a keyboard-operable brush
   - a coverage matrix of provider by time
   - a calendar heatmap of daily history
   - a 16-sector wind rose

   Each has an adjacent `<table>` equivalent. Colour is never the only encoding.
2. **Bucket on the server.**
   - `GET /api/v1/series?variable=&station=…&from=&to=&buckets=` returns, per station, M4-style buckets (`t`, `min`, `max`, `mean`, `first`, `last`, `n`), or raw points when there are fewer points than buckets.
   - `buckets` is at most 1,000. The range is at most 400 days for observations; for `daily_history` variables it can cover the whole record.
   - `GET /api/v1/coverage?from=&to=` returns `ingestion_runs` per provider per hour with status counts. Hours a provider was expected to run but did not are marked missed, using the expected cadence per provider. That cadence is a table pinned to the infra schedules by a test.
   - Both are owner-only (`require_owner`), validated with Pydantic, and `Cache-Control: private, max-age=60`.
3. **A hash route and a lazy chunk.**
   - The page lives at `/#/explore?…`, so it needs no edge change, and the view (variable, stations, range, brush) lives in the URL.
   - It is a `React.lazy` chunk. The budget test asserts that the entry chunk contains no explorer module.
4. **One redactor for everything raw.**
   - `composition/redact.py` processes every record and archived payload the raw viewer or CSV export serves. It drops `latitude`, `longitude`, `lat`, `lon`, `elevation` and `geometry`. It rewrites coordinate-bearing URLs (`/points/…`, `latitude=`, `lat=`) to the town-level point.
   - It fails closed: a response is refused, and logged without the value, if any remaining number matches the configured home latitude or longitude to 3 decimals.
   - Tests scan every exported field.
5. **Read-only.** The explorer never writes. It reads through the bounded contexts' stores (`observations`, `forecasts`, `almanac`), composed in `composition`.

## Consequences
- **Owner-only and on-demand.** The page wakes the database on demand. The first load after an idle spell can take a second or two, so the page shows its loading state.
- **New variables appear automatically.** A variable added to the observations table appears once it is added to the series allow-list (`analytics/series.py`), with no UI change.
- **Two kinds of range.** Long ranges of observations are capped at 400 days, and anything longer uses daily history. This keeps the worst query bounded.
- **No forecast-against-observed chart.** The explorer links to PRD-0008's card instead.
