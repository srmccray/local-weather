---
id: 'TASK-0020'
title: "Make the dashboard an installable PWA with offline last-known snapshot"
status: Complete
prs: ["#56"]
created: 2026-12-24
target_bc: web
target_release: M4
slice_type: feat
persona: "Quinn"
expected_lines: 420
dependencies:
  - TASK-0017
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0005
governing_stories:
  - US-0020
mutation_scope:
  - web/src/offline/snapshot.ts
---

# TASK-0020: Make the dashboard an installable PWA with offline last-known snapshot

## Summary
Make the dashboard installable on a phone, open it offline from the last data the browser saw, and show skeletons instead of a sign-in card while a cold Lambda wakes. The service worker and manifest are hand-written: no new dependencies (no `vite-plugin-pwa`, no Workbox).

**Manifest and icons:**
- `web/public/manifest.webmanifest`:
  - `name` "Greenbank Weather", `short_name` "Weather"
  - `start_url` and `scope` `/`, `display` `standalone`
  - `theme_color` and `background_color` from the day tokens
  - icons 192 and 512 (`any`), plus 512 `maskable`
- `index.html` links it with `crossorigin="use-credentials"`. Every non-API path is behind the edge gate (ADR-0026, TASK-0041), and browsers fetch a manifest without cookies unless told otherwise. Icons are same-origin and fetched from the page, which sends the cookie.
- Icons are PNGs drawn by `scripts/build_icons.py` (stdlib `zlib` and `struct` only, deterministic), plus an `apple-touch-icon` and an SVG favicon. The script's `--check` mode is part of the tests, so the committed icons can't drift from it.

**Service worker (`web/src/offline/sw.ts`, built to `/sw.js`):**
- A second Rollup input in `vite.config.ts` emits `sw.js` at the root without a hash, so its scope is `/`. It imports only `offline/strategy.ts`, so it never shares a chunk with the app.
- `strategy.ts` is pure and unit-tested:
  - `route(url, method, mode)`, which returns one of:
    - `network-first` for navigations and `/data/*.json`
    - `cache-first` for `/assets/*`, which are hashed and immutable
    - `bypass` for `/api/*`, `/healthz`, non-GET methods and other origins
  - `cacheable(status, type, redirected)`: only `200`, same-origin `basic` responses that were not redirected. So a gate `302` or `401` is never cached and never hides a lost session.
  - `shellAssets(html)`: the `/assets/*` URLs referenced by `index.html`.
- **Install:** cache `/`, its shell assets, the manifest and the icons into `lw-shell-<build>`.
- **Activate:** delete other `lw-*` caches and claim clients.
- **Network-first:** a network *error* falls back to the cache, and a gate `401`/`302` or a `5xx` is passed through unchanged. Navigations fall back to the cached `/`.
- **Registration:** `main.tsx` registers after `load`, only in production builds and only on secure origins.

**Gate and skeletons (`SessionGate`):**
- **Cold wake.** While `GET /api/v1/auth/session` is pending, the gate renders `DashboardSkeleton`: the hero skeleton and card placeholders, `aria-busy`, with no data. It replaces "Signing you in…", which now shows only while redirecting.
- **Offline.** If the session request fails with a network error (not an HTTP status) and this browser has a remembered owner, the gate opens on the cached read models. It shows the notice `Offline · showing data from 07:40`, the cached `now.json`'s `generated_at` in local time, or the date as well when it is not today.
  - The owner is remembered as `lw-owner` (`sub` only) in `localStorage` after a verified session.
  - The notice clears on the `online` event, which also retries the session.
- **Sign out.** `OwnerMenu` and the refused card delete every `lw-*` cache and `lw-owner` before navigating. A signed-out or refused browser keeps no weather, and the gate's `refused` path stays the same.
- **Pure logic in `offline/snapshot.ts`:**
  - `offlineNotice(generatedAt, now, zone)`
  - `rememberedOwner(raw)`, which parses `lw-owner` defensively
  - `gateOnFailure(error, online, remembered)`, which returns `offline` or `unavailable`

**Docs:** `web-frontend.md` (offline and install, the cache table, sign-out clearing), `hosting.md` (why the manifest needs `use-credentials` behind the gate; `/sw.js` served with `no-cache`), the how-to "Use the dashboard" (install on iPhone and Android, what offline shows).

## Problem Statement & Context
The app will be glanced at on a phone; a Lambda cold start plus a database wake should never show a blank screen.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0020`](../../user_stories/accepted/us-0020-make-the-dashboard-an-installable-pwa-with-offline.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Offline launch shows the last snapshot
  Given the dashboard was loaded once online and the service worker took control
  When the browser goes offline and reloads
  Then the hero and cards render from the cached read models with "Offline · showing data from" and the snapshot's local time
```

```gherkin
Scenario: Cold wake shows skeletons, not blanks
  Given the session API responds after 2 seconds
  When the dashboard loads
  Then skeleton placeholders render within 100 ms with no weather values and are replaced once the owner is confirmed
```

```gherkin
Scenario: A lost session is never served from cache
  Given the dashboard was loaded once online
  When the read models answer 401 at the edge
  Then the gate starts sign-in instead of showing cached data
```

```gherkin
Scenario: Sign out leaves no weather behind
  Given the dashboard was loaded once online
  When the owner signs out
  Then no lw-* cache and no remembered owner remain
```

```gherkin
Scenario: The app is installable
  Given the production build
  Then index.html links a manifest with use-credentials, the manifest's icons exist at their declared sizes and one is maskable, and /sw.js is served at the root
```

## Mutation Testing Scope
- Target module: `web/src/offline/snapshot.ts`. It is TypeScript, so Mutmut does not apply, and no new mutation tool is added (no new dependencies).
- The web logic in `offline/strategy.ts` and `offline/snapshot.ts` is covered by exhaustive Vitest boundary tables: every `route` branch, every `cacheable` input, and the notice's same-day, other-day and missing-time cases. This is the same treatment as `units` and `freshness` (TASK-0017).

## Hypothesis Invariant Properties
- `tests/test_icons_properties.py`: for any size, `build_icons.png(size)` decodes to a valid PNG of that size whose maskable variant keeps the glyph inside the 80% safe zone. `--check` reproduces the committed files byte for byte.
- In Vitest, `route` is total: every URL and method maps to exactly one strategy, and `/api/*` is always `bypass`.

## Scope & Architectural Invariants
- Target Bounded Context: `web`, plus `scripts/build_icons.py`.
- Estimated Implementation Diff: about 420 lines across `offline/`, `SessionGate`, `OwnerMenu`, the config, the e2e tests and the docs.
- No new npm or pip dependencies.
- The service worker caches only same-origin `200` responses, never `/api/*`. Data stays on the owner's own device, and sign-out clears it.
- The edge gate (ADR-0026) is unchanged. No platform-cdk change is needed, because the manifest is fetched with credentials.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).


- **Gate interaction (checked 2026-12-25):** platform-cdk 0.3.0's `viewerGate` gates every non-API path and has no public-path option. `/data/*` answers `401` JSON, and pages answer `302` to `/api/v1/auth/resume`.
  - A manifest fetched without credentials would get the `302`, so `crossorigin="use-credentials"` is required.
  - The service worker must never cache those responses, which `cacheable` enforces.
- **Cold start:** read models are static S3 files and are fast. Only `GET /api/v1/auth/session` touches the Lambda and the database, so the skeleton belongs in the gate's `checking` state.
- **Build:** Vite 6.4.6 emits one JS and one CSS asset today. `shellAssets` reads them from `index.html` at install, so the worker needs no build manifest.
- **Offline trust:** the cache fills only after a verified session, on the owner's own device. A refused session or a sign-out clears it, and the offline path needs both a network error and a remembered owner.

## Completion Evidence (2026-12-25)

Prod has the following:
- `/sw.js` (text/javascript, 1.9 kB), `manifest.webmanifest` (application/manifest+json) and the five icons (192, 512, maskable 512, apple-touch 180, SVG favicon) are in the site bucket.
- `index.html` (`max-age=300`) links the manifest with `crossorigin="use-credentials"`.
- The ten read models in `data/` were kept by the deploy sync.
- Unsigned requests still answer `302` for `/`, `/sw.js` and the manifest, and `401` for `/data/now.json`, so the gate is unchanged and nothing is public.

Playwright covers the following:
- an offline reload renders the cached hero under `Offline · showing data from HH:MM`
- a 401 at the edge starts sign-in and leaves no `lw-*` cache or remembered owner
- sign-out deletes the caches
- the manifest's icons decode at their declared sizes
- skeletons render before a 2-second session check, pass axe in both themes, and are replaced once the owner is confirmed

Deviation: no Python mutation scope. `offline/strategy.ts` and `offline/snapshot.ts` are covered by exhaustive Vitest tables, and the icon generator by Hypothesis properties.

Install from a phone: Safari **Share → Add to Home Screen**, or Chrome **Install app**. Deployed from #56 on 2026-12-25 (the deploy job succeeded at f451179). CI passed pytest, Vitest (273) and Playwright (54, including the new `pwa` project against `vite preview`) with axe.
