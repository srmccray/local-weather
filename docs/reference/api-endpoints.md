# Reference: API Endpoints

All routes are served by the FastAPI composition root (`src/composition/app.py`). The generated OpenAPI document is at `/openapi.json`.

| Method | Path | Auth | Purpose | Since |
|---|---|---|---|---|
| `GET` | `/healthz` | none | Liveness: `status`, `version`, `environment` (`local\|test\|prod`), `provider_mode` (`live\|fixtures`), `database` (`sqlite\|postgres\|unknown`) | TASK-0001, TASK-0004 |
| `GET` | `/healthz?check_db=true` | none | Same, plus `db`: `"ok"` after `SELECT 1`, or `503` with `"db": "error"` and `status: "degraded"`. Only this form touches the database | TASK-0006 |
| `GET` | `/api/v1/location` | none | Coarse public location: `{"label": "Greenbank, WA", "latitude": 48.09, "longitude": -122.58, "precision": "public", "elevation_m": null}` (2 decimals max, ADR-0021) | TASK-0008 |
| `GET` | `/api/v1/location?precision=exact` | owner | Full configured coordinates and elevation, `"precision": "exact"`. Anonymous: `401`; a non-owner token: `403` | TASK-0007 |
| `GET` | `/api/v1/auth/login?return_to=/path` | none | `302` to identity-service `/oauth/authorize` (PKCE S256, `idp_hint=google`); sets the signed 5-minute `lw_oidc_state` cookie | TASK-0007 |
| `GET` | `/api/v1/auth/callback?code=&state=` | state cookie | Exchanges the code, verifies the token, admits only `OWNER_EMAILS`; `302` to `return_to` with session cookies, else `401`/`403` | TASK-0007 |
| `POST` | `/api/v1/auth/refresh` | refresh cookie + CSRF | Rotates the session (`204`); a rejected refresh clears every session cookie (`401`) | TASK-0007 |
| `POST` | `/api/v1/auth/logout` | CSRF | Clears the session cookies (`204`) | TASK-0007 |
| `GET` | `/api/v1/auth/me` | owner | `{"sub": "...", "email": "..."}` for the signed-in owner | TASK-0007 |
| `GET` | `/api/v1/freshness` | none | One entry per collected source: `source`, `status` (`fresh` while its newest record is under 3 h old, `stale`, or `never`), `last_success_at` and `newest_observed_at` | TASK-0011 |
| `GET` | `/api/v1/observations?station=K0S9&since=<ISO-8601>&limit=500` | none | Observations for one station since `since` (default: last 24 h; naive times read as UTC), oldest first, SI units, UTC, `null` for missing, with `qc` and `revision`. `station` must match `^[A-Z0-9]{3,8}$`; `limit` is 1–2000 | TASK-0010 |

Errors are RFC 7807 Problem Details (`application/problem+json`) with `type`, `title`, `status`, `detail` and `instance`. See [Owner Sign-In](owner-sign-in.md) for the cookie and CSRF contract.
