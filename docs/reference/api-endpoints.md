# Reference: API Endpoints

All routes are served by the FastAPI composition root (`src/composition/app.py`). The generated OpenAPI document is at `/openapi.json`; routes marked **owner** declare the `ownerSession` security scheme.

The site is private (ADR-0026). Every `/api/v1/*` route needs the signed-in owner except the sign-in control routes (`login`, `callback`, `resume`, `refresh`, `logout`). Anonymous calls get `401` and non-owner tokens `403`, before any database access, including when the API is called directly at its `execute-api` URL. Only `/healthz` is public.

| Method | Path | Auth | Purpose | Since |
|---|---|---|---|---|
| `GET` | `/healthz` | none | Liveness: `status`, `version`, `environment` (`local\|test\|prod`), `provider_mode` (`live\|fixtures`), `database` (`sqlite\|postgres\|unknown`) | TASK-0001, TASK-0004 |
| `GET` | `/healthz?check_db=true` | none | Same, plus `db`: `"ok"` after `SELECT 1`, or `503` with `"db": "error"` and `status: "degraded"`. Only this form touches the database | TASK-0006 |
| `GET` | `/api/v1/location` | owner | The configured home point and elevation, `{"label": "Greenbank, WA", "latitude": …, "longitude": …, "precision": "exact", "elevation_m": …}`. Anonymous: `401`; a non-owner token: `403`. The `precision` parameter is gone (ADR-0026) | TASK-0007, TASK-0039 |
| `GET` | `/api/v1/auth/login?return_to=/path` | none | `302` to identity-service `/oauth/authorize` (PKCE S256, `idp_hint=google`); sets the signed 5-minute `lw_oidc_state` cookie | TASK-0007 |
| `GET` | `/api/v1/auth/callback?code=&state=` | state cookie | Exchanges the code, verifies the token, admits only `OWNER_EMAILS`; `302` to `return_to` with session cookies (including `lw_site`), else `401`/`403` | TASK-0007, TASK-0038 |
| `GET` | `/api/v1/auth/resume?return_to=/path` | refresh cookie | Where the edge gate sends unsigned page requests. With a valid refresh token: re-checks `OWNER_EMAILS`, re-mints the access, refresh, CSRF and `lw_site` cookies, and `302`s to `return_to`. Otherwise it clears the session and `302`s to `/api/v1/auth/login?return_to=…`. A non-owner gets `403`. `Cache-Control: no-store` | TASK-0038 |
| `POST` | `/api/v1/auth/refresh` | refresh cookie + CSRF | Rotates the session and re-mints `lw_site` (`204`); a rejected refresh clears every session cookie (`401`) | TASK-0007, TASK-0038 |
| `POST` | `/api/v1/auth/logout` | CSRF | Clears the session cookies (`204`) | TASK-0007 |
| `GET` | `/api/v1/auth/me` | owner | `{"sub": "...", "email": "..."}` for the signed-in owner | TASK-0007 |
| `GET` | `/api/v1/freshness` | owner | One entry per collected source: `source`, `status` (`fresh` while its newest record is inside the source's window, `stale`, or `never`), `last_success_at` and `newest_observed_at`. The windows are 3 h for observations, 6 h for the NWS forecast and 9 h for Open-Meteo | TASK-0011, TASK-0039 |
| `GET` | `/api/v1/admin/storage` | owner | `tables[]` (`table`, `rows`, and `bytes` from `pg_total_relation_size`, `null` on SQLite), `window_days` (30), `forecast_hours_in_window` and `forecast_hours_outside_window` | TASK-0034 |
| `GET` | `/api/v1/forecast/hourly?source=nws&hours=48` | owner | The latest vintage from the current hour on: `source`, `model`, `issued_at` and `hours[]` in SI units and UTC (`temperature_c`, `dewpoint_c`, `humidity_pct`, `wind_speed_ms`, `wind_gust_ms`, `wind_dir_deg`, `precip_probability_pct`, `precip_mm`, `sky_cover_pct`). `source=nws` has model `gridpoint`, issued at the NWS `updateTime`. `source=open-meteo` takes `model=` `best_match` (default), `gfs_hrrr`, `ecmwf_ifs025` or `gem_hrdps_continental`, issued at the 3-hour collection slot. `hours` is 1–168. An unknown source or model answers `422`, and no vintage yet answers `404` | TASK-0012, TASK-0049 |
| `GET` | `/api/v1/forecast/daily?source=nws` | owner | The same vintage, with the same `source` and `model`, rolled up into the next 7 America/Los_Angeles days: `temperature_min_c`, `temperature_max_c`, `precip_mm` (total) and `precip_probability_max_pct` | TASK-0012, TASK-0049 |
| `GET` | `/api/v1/observations?station=K0S9&since=<ISO-8601>&limit=500` | owner | Observations for one station since `since` (default: last 24 h; naive times read as UTC), oldest first, SI units, UTC, `null` for missing, with `qc` and `revision`. `station` must match `^[A-Z0-9]{3,8}$`; `limit` is 1–2000 | TASK-0010, TASK-0039 |

Errors are RFC 7807 Problem Details (`application/problem+json`) with `type`, `title`, `status`, `detail` and `instance`. See [Owner Sign-In](owner-sign-in.md) for the cookie and CSRF contract.
