# Reference: API Endpoints

All routes are served by the FastAPI composition root (`src/composition/app.py`). The generated OpenAPI document is at `/openapi.json`.

| Method | Path | Auth | Purpose | Since |
|---|---|---|---|---|
| `GET` | `/healthz` | none | Liveness: `status`, `version`, `environment` (`local\|test\|prod`), `provider_mode` (`live\|fixtures`), `database` (`sqlite\|postgres\|unknown`) | TASK-0001, TASK-0004 |
| `GET` | `/api/v1/location` | none | Coarse public location: `{"label": "Greenbank, WA", "latitude": 48.09, "longitude": -122.58}` (2 decimals max, ADR-0021) | TASK-0008 |
