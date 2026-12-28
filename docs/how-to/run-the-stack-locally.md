# How-To: Run the Stack Locally

`scripts/dev.py` starts everything for local work (US-0004, PRD-0001).

```bash
uv sync --locked
npm --prefix web ci --ignore-scripts
uv run python scripts/dev.py doctor            # human-readable; add --json for machines
uv run python scripts/dev.py up --db sqlite --offline --seed-week
```

Open http://localhost:5173. The API listens on http://127.0.0.1:8100 (`/healthz`, `/docs`).

| Flag | Effect |
|---|---|
| `--db sqlite` (default) | `DATABASE_URL=sqlite+aiosqlite:///./.local/weather.db` |
| `--db postgres` | Starts digest-pinned Postgres 16 from `compose.dev.yml` on `127.0.0.1:5433` and uses it unless `DATABASE_URL` is already set |
| `--offline` | `PROVIDER_MODE=fixtures`: every provider adapter uses recorded fixtures, and `core.outbound.assert_outbound_allowed` refuses any non-loopback request |
| `--seed-week` | After migrating, seed 7 days of hourly K0S9/KNUW observations derived from the recorded fixtures (ledger provider `seed`) |
| `--no-web` | API only |
| `--port N` | API port (default `8100`) |

Every `up` first applies the Alembic migrations (`scripts/migrate.py`). With `--db sqlite`, a `DATABASE_URL` that starts with `sqlite` is respected.

`GET /healthz` reports `provider_mode` and `database`, so you can confirm the mode the API actually runs in.

## Read models

The dashboard reads static JSON from `/data/` (TASK-0031). To produce it locally, run the collector once:

```bash
uv run python scripts/dev.py collect --offline   # same --db flag as up
uv run python scripts/dev.py nowcast --offline   # nowcast.json only (TASK-0088)
```

The dashboard reads only these files, so run `collect` once before `up` to see the hero. Without them the hero says "No observations yet." The `US`/`Metric` toggle in the header is remembered per browser.


It migrates, runs every due source, and writes `now.json`, `hourly.json` and `daily.json` to `web/public/data/`. That directory is git-ignored, and Vite serves it at http://localhost:5173/data/. Set `READ_MODEL_URL` to write somewhere else.

## Doctor checks

| Check | Fails or warns when | Fix |
|---|---|---|
| `python` | Python < 3.13 | `uv python install 3.13` |
| `uv`, `node`, `npm` | not on `PATH` | install the tool |
| `node-version` | Node < 22 | install Node.js 22 LTS |
| `web-deps` (warn) | `web/node_modules` missing | `npm --prefix web ci --ignore-scripts` |
| `.env` (warn) | no `.env` | optional: `cp .env.example .env` |
| `port-8100`, `port-5173` (warn) | port in use | stop the other process |

`doctor` exits `1` when any check fails. Keep precise home coordinates only in your private `.env` (ADR-0021).
