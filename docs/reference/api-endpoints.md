# Reference: API Endpoints

All routes are served by the FastAPI composition root (`src/composition/app.py`). The generated OpenAPI document is at `/openapi.json`.

| Method | Path | Auth | Purpose | Since |
|---|---|---|---|---|
| `GET` | `/healthz` | none | Liveness: `{"status": "ok", "version": "...", "environment": "local\|test\|prod"}` | TASK-0001 |
