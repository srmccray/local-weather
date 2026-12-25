# Reference: API Endpoints

All routes are served by the FastAPI composition root (`src/composition/app.py`). The generated OpenAPI document is at `/openapi.json`.

| Method | Path | Auth | Purpose | Since |
|---|---|---|---|---|
| `GET` | `/healthz` | none | Liveness: `status`, `version`, `environment` (`local\|test\|prod`), `provider_mode` (`live\|fixtures`), `database` (`sqlite\|postgres\|unknown`) | TASK-0001, TASK-0004 |
| `GET` | `/api/v1/location` | none | Coarse public location: `{"label": "Greenbank, WA", "latitude": 48.09, "longitude": -122.58}` (2 decimals max, ADR-0021) | TASK-0008 |
| `GET` | `/api/v1/observations?station=K0S9&since=<ISO-8601>&limit=500` | none | Observations for one station since `since` (default: last 24 h; naive times read as UTC), oldest first, SI units, UTC, `null` for missing, with `qc` and `revision`. `station` must match `^[A-Z0-9]{3,8}$`; `limit` is 1–2000 | TASK-0010 |
