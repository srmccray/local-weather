# local-weather

A personal weather dashboard for **Greenbank, WA (Whidbey Island)**, planned for **[weather.stephenmccray.com](https://weather.stephenmccray.com)**. It starts with free public data (NWS, Open-Meteo, NOAA tides, ACIS/CoCoRaHS climate records) and will later take readings from a home weather station. It keeps its own long-term local record and renders it as a phone-first dashboard: Now, Next 48 h, 7-day, Coast & Sky, and History.

Governed end-to-end by **SpecOps** Project Management as Code. Built on the shared polyrepo platform:

| Dependency | Role here |
|---|---|
| [`platform-ci`](https://github.com/srmccray/platform-ci) | Dev-only CLI, git hooks, CI composite actions and reusable deploy/canary/pages workflows (SHA-pinned) |
| [`platform-cdk`](https://github.com/srmccray/platform-cdk) | CDK constructs: CloudFront + S3, HTTP API, ARM64 container Lambda, OIDC deploy roles, alarms (SHA-pinned) |
| [`identity-service`](https://github.com/srmccray/identity-service) | Google-only owner sign-in through a Stateless Cookie BFF; public weather needs no account |

## Quickstart

```bash
uv sync --locked
npm --prefix web ci --ignore-scripts
uv run platform-ci hooks install --repo .
uv run python scripts/dev.py doctor
uv run python scripts/dev.py up --db sqlite --offline   # API :8100 + web :5173, no outbound network
```

See [Run the stack locally](docs/how-to/run-the-stack-locally.md).

## Local preflight (same gates as CI)

```bash
uv lock --check
uv run platform-ci invariants --all
uv run platform-ci supply-chain
uv run platform-ci specops-guard --check-graph
uv run ruff check src tests scripts && uv run ruff format --check src tests scripts
uv run mypy src
uv run pytest
uv run python scripts/export_openapi.py --check
npm --prefix web run lint && npm --prefix web run typecheck && npm --prefix web test && npm --prefix web run test:e2e
```

Execution order and PR groups: [roadmap](docs/project/backlog/ROADMAP.md).

## Working on it (Claude Code or Antigravity)

- Agent rules: [`AGENTS.md`](AGENTS.md) (full constitution), [`CLAUDE.md`](CLAUDE.md), [`GEMINI.md`](GEMINI.md). Skills (`/curate`, `/health`, `/worker`, `spec-ops`) live in `.agents/skills/`, and `.claude/skills` links to the same files.
- Autonomous workers run through `agy` (`[execution].agent_command` in `specops.toml`).
- SpecOps itself is not a dependency of this repo; run it from the sibling checkout:
  ```bash
  uv run --project ../spec-ops spec-ops health
  uv run --project ../spec-ops spec-ops trace --verify
  ```

## Privacy

This repository and its docs site are public. The precise home location is held in SSM and git-ignored `.env` files only ([ADR-0021](docs/project/adrs/accepted/adr-0021-home-location-privacy.md)).

## Data credits

Weather data from the National Weather Service, NOAA CO-OPS, [Open-Meteo](https://open-meteo.com/) (CC BY 4.0), ACIS/CoCoRaHS and AirNow. Radar: [Weather data by RainViewer](https://www.rainviewer.com/), used for this personal dashboard under RainViewer's personal-use terms. The coastline is [Natural Earth](https://www.naturalearthdata.com/) (public domain).

## Documentation

- [Data sources, features and structure research](docs/explanation/weather-data-sources-and-feature-research.md)
- [PRD registry](docs/project/product/REGISTRY.md) · [ADR registry](docs/project/adrs/REGISTRY.md) · [Priority queue](docs/project/backlog/PRIORITY.md)
