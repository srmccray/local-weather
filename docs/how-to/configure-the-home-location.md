# How-To: Configure the Home Location

The repository and docs site are public, so the precise home location is configuration only (ADR-0021, US-0008).

| Where | How |
|---|---|
| Production | SSM parameters `/local-weather/prod/HOME_LAT`, `HOME_LON`, `HOME_ELEVATION_M` as `SecureString`; the stack (TASK-0006) injects them as environment variables |
| Local | `HOME_LAT`, `HOME_LON`, `HOME_ELEVATION_M` in your git-ignored `.env` (start from `.env.example`) |
| CI | Optional repository secrets `HOME_LAT`, `HOME_LON` and `HOME_ADDRESS`, used only by the leak check |

Unset values fall back to the town-level `48.09, -122.58`.

## What the app exposes

- `GET /api/v1/location` (anonymous) returns `{"label": "Greenbank, WA", "latitude": 48.09, "longitude": -122.58}`. It always goes through `core.location.public_projection`, which rounds to 2 decimals (~1 km).
- `Settings` and `HomeLocation` hide the coordinates in `repr`, so they don't reach logs or tracebacks.
- The owner-only `?precision=exact` view arrives with sign-in (TASK-0007).

## Leak check

```bash
uv run python scripts/check_location_leak.py
```

The check reads `HOME_LAT` / `HOME_LON` (and an optional `HOME_ADDRESS`) from the environment or `.env`. It fails, naming the files, if any tracked file contains either coordinate at 4+ decimals (rounded or truncated, either sign) or the address. It runs in pre-push, preflight and CI. When no precise location is configured, it prints `SKIP` and exits 0.
