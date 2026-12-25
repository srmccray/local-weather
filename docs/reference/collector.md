# Reference: Hourly Collector

The `collect` job (TASK-0011) runs once an hour from the `local-weather-collect` schedule. It decides which sources are due, fetches them, archives every raw payload, and writes everything to Neon in one transaction (ADR-0018, ADR-0024).

## Sources

| Source | Cadence | Stations | Window |
|---|---|---|---|
| `nws-observations` | 1 h | `K0S9` (Port Townsend airport), `KNUW` (NAS Whidbey), `KPAE` (Everett), `C1035` (CWOP Port Townsend, 5-minute) | trailing 3 h |
| `nws-forecast` | 1 h | the raw gridpoint `/gridpoints/SEW/121,92` (TASK-0012) | the current issuance |
| `open-meteo` | 3 h | one multi-model call at the town point: `best_match`, `gfs_hrrr`, `ecmwf_ifs025`, `gem_hrdps_continental` (TASK-0049) | 7 days |

- **Cadence:** a source is due when it has never succeeded, or when at least its cadence, less 10 minutes of scheduler jitter, has passed since its last successful run (`ingestion.scheduler_policy.due`). Cadence is data, so adding a source needs no infrastructure change.
- **Forecast vintages:** each run fetches the raw gridpoint, expands its interval layers into hourly SI values, and appends one vintage per NWS `updateTime` (ADR-0023). A run that sees an issuance it already has reports `inserted: 0`. The raw payload is archived under `raw/nws-forecast/`, separately from the observation batch. Open-Meteo vintages are issued at the 3-hour slot. A model whose hours hash the same as its latest stored vintage is skipped, and its raw payloads go to `raw/open-meteo/`.
- **Window:** NWS publishes reports up to about 2 hours late, so each run re-requests the last 3 hours. The store's upsert is idempotent, so the overlap only costs a comparison.

## One run

1. Read each source's last successful run from the `ingestion_runs` ledger.
2. Fetch every station concurrently, each with a 20 s timeout. A station that fails is listed in `failed_stations`, and the others still count.
3. While fetching, capture every `200` response into one archive batch, `raw/nws/<yyyy>/<mm>/<dd>/<started>.json.gz`, using the [payload archive](payload-archive.md).
4. Write all observations in one `record_observations` call, which is one transaction and one ledger row. If every station failed, write a `failed` ledger row instead.

The job returns a summary:

```json
{"job": "collect", "status": "ok", "started_at": "…",
 "sources": [{"source": "nws-observations", "status": "ok", "inserted": 30, "updated": 0, "failed_stations": []}]}
```

`status` is `degraded` when any source is `partial` or `failed`.

## Failures

- **Provider failures:** a timeout, an HTTP error or a malformed payload is reported in the summary and never raised.
- **Database failures:** these raise, so EventBridge Scheduler retries twice and then parks the event in the schedule's dead-letter queue.

## Metrics and alarms

Each run prints one CloudWatch [Embedded Metric Format](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format_Specification.html) line. CloudWatch turns it into metrics in namespace `LocalWeather`, with dimension `FunctionName`, at no cost beyond the log line:

| Metric | Meaning |
|---|---|
| `CollectorRunOk` | `1` when every source is `ok` or `skipped`, otherwise `0` |
| `RowsWritten` | observations inserted plus updated |
| `NewestObservationAgeSeconds` | age of the newest stored observation across all stations; omitted until one exists |

Two alarms email the `ApiMonitoring` topic (TASK-0044):

| Alarm | Fires when | Missing data |
|---|---|---|
| `CollectorNotRunningAlarm` | `CollectorRunOk` sums to less than 1 over 3 h | counts as breaching, because no run is the failure |
| `ObservationsStaleAlarm` | the minimum `NewestObservationAgeSeconds` is over 3 h for 2 consecutive hours | not breaching, because the first alarm covers it |

The age uses the newest observation across all stations, because single stations lag: K0S9 is often about 2 hours behind.

## Freshness

`GET /api/v1/freshness` reports each source's `last_success_at`, `newest_observed_at` and `status`:
- `fresh`: the newest record is younger than the source's window: 3 hours for observations (by `observed_at`) 6 hours for the NWS forecast (by `issued_at`, since NWS can skip a few hourly reissues), and 9 hours for Open-Meteo (three slots)
- `stale`: it is older
- `never`: there is no data yet

## Local runs

With `PROVIDER_MODE=fixtures`, the collector replays the recorded payloads in `src/providers/fixtures/nws/observations_<station>.json`, so no request leaves the machine (ADR-0020).
