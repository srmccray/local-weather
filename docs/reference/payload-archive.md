# Reference: Raw Payload Archive

S3 is the permanent, replayable record of every provider response (ADR-0018 item 2, ADR-0023, TASK-0032). The database holds only compact data that can be rebuilt.

## Layout

```
raw/<provider>/<yyyy>/<mm>/<dd>/<run-start UTC, YYYYMMDDTHHMMSS.ffffffZ>.json.gz
```

Each run writes **one** gzip object per provider:

```json
{"format": 1, "provider": "nws", "run_started": "...",
 "fetches": [{"url": "...", "fetched_at": "...", "status": 200, "payload": {...}}]}
```

- Keys are zero-padded UTC with microseconds. For one provider they sort chronologically and are unique per instant.
- Only `200` JSON responses are archived. A `304` revalidation fetched nothing new.
- In production the bucket moves objects to **Glacier Instant Retrieval after 90 days**. The bucket and its lifecycle rule are provisioned with the stack (TASK-0006).

## Configuration

`ARCHIVE_URL` selects the adapter (`ingestion.archive.archive_from_url`):

| Value | Adapter |
|---|---|
| `file://<path>` (default `file://.local/archive`) | `FileArchive`, for dev and tests |
| `s3://<bucket>/<prefix>` | `S3Archive` (boto3, default credentials chain) |

## Archiving a run

```python
async with build_nws_adapter(settings) as nws, archiving(nws, archive, "nws") as archived:
    obs = await archived.latest_observation("K0S9")
```

`archiving()` hooks the adapter's httpx client response event, so provider code doesn't change. It flushes the batch when the block exits.

## Replay

```bash
uv run python scripts/replay.py --since 7d                    # or 36h, or an ISO-8601 instant
uv run python scripts/replay.py --since 2026-12-01T00:00:00Z --archive-url s3://bucket/prefix --url "$DATABASE_URL"
```

- Replay lists the day prefixes in the window and re-normalizes every archived `…/observations/latest` payload with the same code the collector uses. It ingests them as one idempotent `replay` run, so re-running replay is harmless.
- Each record keeps its original `fetched_at`.
- Forecast vintages and alerts join replay with TASK-0012 and TASK-0013.
