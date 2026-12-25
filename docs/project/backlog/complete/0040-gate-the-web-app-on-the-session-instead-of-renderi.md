---
id: 'TASK-0040'
title: "Gate the web app on the session instead of rendering anonymously"
status: Complete
prs: ["#29"]
created: 2026-12-25
target_bc: web
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 240
dependencies:
  - TASK-0038
  - TASK-0039
governing_adrs:
  - ADR-0015
  - ADR-0016
governing_prds:
  - PRD-0010
governing_stories:
  - US-0040
mutation_scope: []
---

# TASK-0040: Gate the web app on the session instead of rendering anonymously

## Summary
Boot the SPA behind a session gate.

**`web/src/SessionGate.tsx`** wraps `<App/>` in `main.tsx`.
- On mount it calls `fetchOwner()`, which runs `GET /api/v1/auth/me` through the existing single-flight refresh in `apiFetch`.
  - Owner: render the children with the owner in context.
  - `401`, or refresh failed: call `window.location.assign(resumeUrl())` and render only a "Signing you in…" status card, with no header and no weather.
  - `403`: render "This site is private", with a Sign out button that clears the cookies.
  - Network error: render "Service unavailable · Retry".

**`web/src/api/session.ts`**
- Replace `loginUrl` with `resumeUrl(returnTo = location.pathname + location.search)`, which builds `/api/v1/auth/resume?return_to=…`. Resume falls back to Google sign-in itself (TASK-0038).
- Add `/api/v1/auth/resume` to `AUTH_CONTROL`.
- Export `onSessionLost(handler)`. When an `apiFetch` call (including a `/data/*.json` read model, TASK-0031) still answers `401` after the refresh attempt, it calls the handler. The gate's handler redirects to resume, so a session revoked while a tab is open lands back on sign-in and then on the same page.

**`web/src/OwnerMenu.tsx`**
- Drop the anonymous "Owner sign in" link and its `anonymous` state.
- Take the owner from the gate context.
- Sign out: `POST /logout`, then `location.assign(resumeUrl("/"))`. With the refresh cookie gone, that goes straight to sign-in.

**Unchanged:** `StatusChip` keeps calling `/healthz`, and the tokens and layout stay the same. Only the boot and the header change.

**PWA rule (carried to TASK-0020):** the service worker must never cache a redirect or a `401`. An offline snapshot is shown only to a device that already had a session.

**Docs:** `docs/reference/web-frontend.md` describes the gate and the session-lost flow.

## Problem Statement & Context
In prod the edge redirects unsigned page loads before the SPA is served (TASK-0041), so this gate is the second line of defence. It covers:
- a cached tab whose `lw_site` has expired
- a session revoked while the page is open
- local dev, where no edge exists

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0040`](../../user_stories/accepted/us-0040-gate-the-web-app-on-the-session-instead-of-renderi.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes are verified through the rendered DOM (Vitest + Testing Library, with `fetch` and `location.assign` stubbed at the browser boundary) and through Playwright against the dev server and backend (ADR-0003, ADR-0006).
2. Playwright stubs the identity issuer (`http://127.0.0.1:8000/**`) with `page.route`, so there is no live network (ADR-0020).
3. `npm run lint`, `npm run typecheck`, `npm test` and `npm run test:e2e` pass.
4. Touched source files stay strictly under 500 lines (ADR-0002).
5. `web-frontend.md` is updated.

## Acceptance Criteria

```gherkin
Scenario: Anonymous visit is sent to sign-in and paints no weather
  Given a browser with no cookies (Playwright, dev server plus backend in test mode, issuer stubbed)
  When it opens `/history?unit=c`
  Then it requests `/api/v1/auth/resume?return_to=%2Fhistory%3Funit%3Dc`, which redirects to the issuer's `/oauth/authorize`, and the page never showed the `Now` heading
```

```gherkin
Scenario: The signing-in state is accessible
  Given a browser with no cookies and the redirect to resume intercepted
  When the gate renders
  Then only the "Signing you in…" status is visible and the Axe WCAG 2 AA scan finds no serious or critical violations, in light and dark themes
```

```gherkin
Scenario: Expired session returns to sign-in for the same page
  Given a signed-in owner on `/history` (Vitest, stubbed fetch) whose next API call answers `401` and whose refresh answers `401`
  When the call completes
  Then `location.assign` is called with `/api/v1/auth/resume?return_to=%2Fhistory`
```

```gherkin
Scenario: Sign-out leaves no weather on screen
  Given a signed-in owner
  When they choose Sign out
  Then `POST /api/v1/auth/logout` is sent with the CSRF header and `location.assign` is called with `/api/v1/auth/resume?return_to=%2F`
```

```gherkin
Scenario: A non-owner sees only the private notice
  Given `/api/v1/auth/me` answers `403`
  When the app boots
  Then it shows "This site is private" and a Sign out button, and no weather
```

## Mutation Testing Scope
- None. ADR-0009 scopes mutation to Python domain modules, and the web code has no mutation tool (Stryker is not adopted).
- The Vitest scenarios and the `return_to` property below cover `session.ts` and `SessionGate.tsx`.

## Hypothesis Invariant Properties
- Vitest, with generated same-origin paths and queries (a table of fixed generated cases, because fast-check is not a dependency): `resumeUrl(p)` decodes to a `return_to` that the BFF's `sanitize_return_to` returns unchanged.
- Python side: a Hypothesis test over `sanitize_return_to` confirms that every single-slash path built the way `resumeUrl` encodes it round-trips.

## Scope & Architectural Invariants
- Target bounded context: `web` (single bounded context).
- estimated_lines: 240.
- Touched source files stay strictly under 500 lines (ADR-0002).
- Do not add a router dependency. The gate works on `location.pathname + location.search`.

## Completion Evidence (2026-12-25)

Merged in #29 (`feat(task-0040)`).

- **Gate:** `SessionGate` wraps the app. A `401` sends the browser to `/api/v1/auth/resume` with the path and query, a `403` shows the private notice, and errors offer Retry.
- **Playwright:** follows resume → login → the stubbed issuer and runs Axe on the signing-in state, light and dark, on Pixel 7 and desktop. It passed in CI on #29.
