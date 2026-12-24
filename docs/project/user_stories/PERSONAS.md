# User Personas

Archetypes for local-weather, a personal weather dashboard for Greenbank, WA (Whidbey Island).

---

## 1. Wren — The Whidbey Homeowner (primary)
- **Role**: Owner of the dashboard and its data; lives in Greenbank on central Whidbey Island. Checks the weather on a phone several times a day and on a laptop when planning.
- **Pain Points**:
  - Forecasts for `Seattle` miss the Olympic rain shadow, convergence zone and island wind.
  - Tides, marine forecasts, radar and alerts live on separate sites.
  - No record of what the weather actually did at home.
- **Goals**:
  - Know what it is like outside and what is coming in one glance.
  - Get warned about king tides, wind storms and smoke.
  - Build a long local record and compare it to normal.
- **Success signals**: Opens the dashboard instead of three other apps; trusts its freshness chip.

---

## 2. Guest — Family, Neighbours and Visitors
- **Role**: Reads the public dashboard without signing in.
- **Pain Points**:
  - Does not want an account to check the weather.
- **Goals**:
  - A fast, readable public page for Greenbank.
- **Success signals**: Public views load without sign-in and never reveal the precise home location.

---

## 3. Quinn — The UX/UI Designer
- **Role**: Owns interaction design, visual language and accessibility.
- **Pain Points**:
  - Dense weather dashboards that bury the answer.
  - Blank screens during serverless cold wakes.
- **Goals**:
  - Phone-first layouts, legible charts and honest data states.
  - WCAG AA everywhere.
- **Success signals**: Charts are keyboard and screen-reader usable; skeletons replace blanks.

---

## 4. Dev — The Developer Experience Engineer
- **Role**: Keeps the inner loop fast for humans and agents (Claude Code and Antigravity).
- **Pain Points**:
  - Flaky tests that hit live weather APIs.
  - Setup that needs cloud credentials.
- **Goals**:
  - Clone to running offline dashboard in about two minutes.
  - The same gates locally and in CI via platform-ci.
- **Success signals**: `dev.py up --offline` works on a clean machine; preflight matches CI.

---

## 5. Rowan — The Sensor Tinkerer (future)
- **Role**: Installs and maintains a home weather station and wants its data in the dashboard.
- **Pain Points**:
  - Vendor clouds that lock data in.
  - Public stations 10+ km away that do not reflect the yard.
- **Goals**:
  - Readings from the yard preferred automatically when fresh.
- **Success signals**: Home readings appear within two minutes and fall back gracefully.

---
