---
id: 'TASK-0038'
title: "Mint an edge-verifiable site-session cookie at sign-in, refresh and sign-out"
status: Complete
prs: ["#29"]
created: 2026-12-25
target_bc: composition
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 360
dependencies:
  - TASK-0007
  - TASK-0036
governing_adrs:
  - ADR-0015
  - ADR-0021
governing_prds:
  - PRD-0010
governing_stories:
  - US-0038
mutation_scope:
  - src/composition/site_session.py
---

# TASK-0038: Mint an edge-verifiable site-session cookie at sign-in, refresh and sign-out

## Summary
Add `src/composition/site_session.py`, a pure module (no I/O) that mints and verifies `lw_site`. The format must match what platform-cdk 0.3.0's `viewerGate` verifies (`src/edge-routing/viewer-gate.ts` at the pinned SHA `b3900b4…`).

**Cookie format**
- A compact JWS: `b64url(header).b64url(payload).b64url(sig)`, with no base64 padding.
- Header: `{"alg":"HS256","kid":<kid>}`.
- Payload: `{"v":1,"iat":<s>,"exp":<s>}`. `exp = iat + 43200`, which is 12 h. It carries no email and no subject.
- Signature: `HMAC-SHA256(secret.encode("utf-8"), header + "." + payload)`. The edge calls `crypto.createHmac('sha256', <KVS string value>)`, which uses the UTF-8 bytes of the stored string, so the secret is a printable string (`secrets.token_urlsafe(32)`), never raw bytes.
- `verify(token, ring, now)` mirrors the edge's checks: exactly 3 parts, `alg == "HS256"`, a non-empty string `kid` that is in the ring, a numeric `exp` greater than `now`, and a constant-time signature comparison.

**Key ring** (`SiteKeyRing`)
- Parsed from the SecureString `SITE_SESSION_KEYS`, which is JSON: `{"active":"<kid>","keys":{"<kid>":"<secret>",…}}`.
- A kid matches `[A-Za-z0-9_-]{1,32}`.
- Parsing rejects a missing or unknown `active` kid, or an empty key map.

**Settings** (`core/settings.py`)
- `site_session_keys: str = Field(default="", repr=False)`.
- `validate_runtime_secrets` makes it required in prod.
- Local and test use a per-process ephemeral ring, like `EPHEMERAL_STATE_KEY`.

**Hot reload in prod** (`composition/runtime_config.py`)
- `site_key_ring()` re-reads `${SSM_PARAMETER_PREFIX}/SITE_SESSION_KEYS` at most every 300 s.
- Settings are otherwise cached for the life of the container. Without the reload, a warm Lambda would keep minting with a retired kid after rotation, and the edge would bounce the owner between `/resume` and the gate.
- Outside prod it returns the settings' ring.

**BFF** (`composition/auth_bff.py`)
- `set_session` also sets `lw_site`: `Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=43200`.
- `/callback` and `/refresh` mint it only after `verified_owner` passes.
- `clear_session` deletes it.
- The refresh cookie path widens from `/api/v1/auth/refresh` to `/api/v1/auth`, so `/resume` can read it. `clear_session` also deletes the legacy path.
- New `GET /api/v1/auth/resume?return_to=…`:
  - With a refresh cookie: exchange it, run `verified_owner`, then `set_session` (access, refresh, CSRF and site cookies) and `302` to `sanitize_return_to(return_to)`.
  - With no refresh cookie, or a rejected exchange: clear the session and `302` to `/api/v1/auth/login?return_to=<sanitized>`.
  - A 403 for a non-owner is the existing Problem Details, with the session cleared.
  - It needs no CSRF token. It is a top-level GET that only refreshes the caller's own session and never takes a token from the query.
  - `auth_bff.py` is 238 lines, so the resume route and the site-cookie helpers go in a new `composition/auth_resume.py` if `auth_bff.py` would pass ~400 lines.

**Rotation** (`scripts/rotate_site_key.py`, run by the owner with their AWS profile)
- `init`: creates `SITE_SESSION_KEYS` with one generated kid if it is absent. It refuses to overwrite.
- `sync --kvs-arn <arn>`: puts every SSM kid into the KeyValueStore and deletes KVS kids that SSM no longer holds. It looks up the store's ETag through `cloudfront-keyvaluestore describe-key-value-store`. Run it after the first gated deploy, when the store exists.
- `rotate`: adds a new kid to the KVS **first**, then sets it `active` in SSM. The old kid stays in both.
- `retire --older-than 13h`: drops kids that are not active and are older than 13 h, from SSM and then the KVS. The 13 h is the 12 h cookie lifetime plus the 300 s reload, with margin. Kids carry their creation time as `<yyyymmddHHMM>-<rand>`.
- `revoke-all`: rotates and then retires immediately. This is the kill switch, ending every session at once.
- Each command prints only kids, never secrets.
- The AWS calls sit behind a small port, so tests drive the CLI against an in-memory fake (ADR-0020).

**ADR-0026** records this task's decision: *Private Site Behind an Edge-Verified Session Cookie*. It supersedes ADR-0015 §3 (anonymous access), amends ADR-0018 §1 ("public page views" becomes "page views"), and amends ADR-0021 (no anonymous location projection; read models use the fixed town point). Add the row to `REGISTRY.md`. ADR-0025 is already taken by tagged releases, so the PRD's "ADR-0025" now means ADR-0026.

**Docs**
- `docs/reference/api-endpoints.md` gains `/resume`.
- `docs/reference/owner-sign-in.md` gains the `lw_site` cookie, the widened refresh-cookie path and `SITE_SESSION_KEYS`.
- A new `docs/how-to/rotate-the-site-session-key.md` covers the script.

## Problem Statement & Context
The existing cookies can't serve the edge:
- `lw_access_token` is scoped to `Path=/api` and is RS256. The edge can't see it on page requests, and CloudFront Functions have no RSA support.
- The refresh cookie is scoped to the refresh route.

A separate 12 h HMAC cookie fits CloudFront Functions. Re-minting it on refresh means an active owner never notices it, and silent resume (decided 2026-12-25) covers a lapsed cookie without a Google round trip.

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0038`](../../user_stories/accepted/us-0038-mint-a-site-session-cookie-at-sign-in-that-the-edg.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes are verified strictly through the public HTTP routes, the `rotate_site_key.py` CLI, and the module's public functions (ADR-0003).
2. All unit, BDD (`pytest-bdd`) and property tests pass. The tests use the identity-client test issuer and recorded transports, with no live network (ADR-0020).
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.
5. Cross-check: a test re-implements the edge's verification steps exactly as written in the pinned `viewer-gate.ts` and accepts the minted cookie. A minted token for kid `k`, with a fixed secret and clock, matches a pinned golden string.

## Acceptance Criteria

```gherkin
Scenario: Sign-in sets the site cookie
  Given the identity-client test issuer and an owner `owner@example.com`
  When the owner completes `/api/v1/auth/login` → `/api/v1/auth/callback`
  Then the response sets `lw_site` with `Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=43200`, and the cookie verifies with the active key and expires within 12 h
```

```gherkin
Scenario: Refresh re-mints the site cookie
  Given a signed-in owner whose `lw_site` is about to expire
  When the SPA calls `POST /api/v1/auth/refresh` with a valid CSRF header
  Then a new `lw_site` with a later `exp` is set alongside the new access token
```

```gherkin
Scenario: Sign-out clears the site cookie
  Given a signed-in owner
  When `POST /api/v1/auth/logout` is called
  Then `lw_site`, the access, refresh (both paths) and CSRF cookies are all cleared
```

```gherkin
Scenario: Resume re-mints a lapsed site cookie without a Google round trip
  Given a signed-in owner whose `lw_site` has expired but whose refresh token is valid
  When the browser follows the edge redirect to `GET /api/v1/auth/resume?return_to=%2Fhistory`
  Then the response sets a fresh `lw_site` and access cookie and redirects to `/history` without contacting `/oauth/authorize`
```

```gherkin
Scenario: Resume without a refresh token starts sign-in
  Given a browser with no refresh cookie
  When it requests `GET /api/v1/auth/resume?return_to=%2Fhistory`
  Then it is redirected to `/api/v1/auth/login?return_to=%2Fhistory`
```

```gherkin
Scenario: Resume never redirects off-site
  Given a signed-in owner with a valid refresh token
  When it requests `GET /api/v1/auth/resume?return_to=https%3A%2F%2Fevil.example`
  Then it is redirected to `/`
```

```gherkin
Scenario: A non-owner never receives a site cookie
  Given a Google account that identity-service authenticates but that is not in `OWNER_EMAILS`
  When it completes the callback
  Then the response is the existing 403 Problem Details and sets no `lw_site` cookie
```

```gherkin
Scenario: Rotation keeps sessions valid and retire removes the old key
  Given a key ring with active kid A in the fake SSM and KVS
  When `rotate_site_key.py rotate` and then `retire --older-than 0s` run
  Then a cookie minted with A verifies after `rotate` but not after `retire`, a cookie minted with the new kid verifies throughout, and no secret is printed
```

## Mutation Testing Scope
- Target module: `src/composition/site_session.py`.
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009). Add it to `[tool.mutmut].only_mutate`.

## Hypothesis Invariant Properties
- `verify(mint(ring, now), ring, now') is True` for any ring, kid and `now <= now' < now + 43200`, and is False for any `now' >= now + 43200`.
- Flipping any byte of the header, payload or signature segment fails verification.
- Minted tokens decode to exactly `{v, iat, exp}` and never contain the principal's email or `sub` (asserted over generated principals).
- Ring JSON round-trips: `parse(dump(ring)) == ring`, and parsing rejects an `active` kid that has no key.

## Scope & Architectural Invariants
- Target bounded context: `composition` (single bounded context). The `core/settings.py` field is the only change outside it.
- estimated_lines: 360. The rotation script (~120) is the bulk.
- Touched source files stay strictly under 500 lines (ADR-0002).
- No identity-service change: the access token is still verified offline in the BFF.
- The key value is never logged or printed. `site_session_keys` uses `repr=False`.
- Ships in the one Group P PR with TASK-0039–0041. Before that PR merges, run `rotate_site_key.py init` against prod SSM so the prod settings validation passes on deploy.

## Completion Evidence (2026-12-25)

Merged in #29 (`feat(task-0038)`), deployed by run 51831875884.

- **Prod key ring:** `SITE_SESSION_KEYS` was seeded in SSM with `rotate_site_key.py init` (SecureString v1, one kid) and mirrored to the edge with `sync`. `status` shows the same kid in SSM and at the edge.
- **Resume:** `GET /api/v1/auth/resume?return_to=%2F` with no session answers `302` to `/api/v1/auth/login?return_to=%2F` in prod.
- **Format:** a cookie minted by `composition.site_session.mint` from the prod ring passes the live CloudFront gate (`/` answers `200`). This matches the golden-vector cross-check in `infra/tests/edge-gate.test.ts`.
- **Mutation:** mutmut on `site_session.py` killed 145 of 159 mutants (91%) before the follow-up assertions.
