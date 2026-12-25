# ADR-0026: Private Site Behind an Edge-Verified Session Cookie

## Status
Accepted

## Date
2026-12-25

## Context
PRD-0010 makes weather.stephenmccray.com private: nothing about the weather is shown until the owner has signed in. Until now ADR-0015 §3 let anonymous visitors read the dashboard, and only the owner panels needed a session.

- The SPA and the static read models (`/data/*`) are served from S3 through CloudFront and never reach the Lambda (ADR-0018, ADR-0024). The edge itself must refuse anonymous requests.
- CloudFront Functions (runtime 2.0) offer HMAC and KeyValueStore but no RSA, so they cannot verify identity-service's tokens. The access cookie is also scoped to `/api`, so the edge never sees it on page requests.
- The `execute-api` URL is reachable directly, so the API cannot rely on the edge.

## Decision
1. **Site cookie.** At callback, refresh and resume, the BFF mints `lw_site`, but only after the `OWNER_EMAILS` check passes.
   - **Format:** a compact HS256 JWS with header `{"alg":"HS256","kid"}` and payload `{"v":1,"iat","exp"}`, valid for 12 h. It carries no email and no subject.
   - **Attributes:** `Path=/; HttpOnly; Secure; SameSite=Lax`.
   - **Verification:** platform-cdk's opt-in `viewerGate` (0.3.0) checks it on every non-API behaviour, against the secret stored under its `kid` in a CloudFront KeyValueStore.
2. **Silent resume.** The edge redirects unsigned page requests to `GET /api/v1/auth/resume?return_to=…`.
   - With a valid refresh token, it re-checks the allow-list, re-mints every session cookie and redirects back.
   - Otherwise it starts Google sign-in.
   - The refresh cookie's path widens to `/api/v1/auth` so `resume` can read it. JSON read models answer `401` instead of a redirect.
3. **Keys.** SSM `SITE_SESSION_KEYS` (`{"active", "keys"}`) is the source of truth, and `scripts/rotate_site_key.py` mirrors it into the KVS.
   - **Order:** a new kid reaches the KVS before it becomes active, and a retired kid leaves SSM before the KVS.
   - **Reload:** the Lambda re-reads the parameter at most every 5 minutes.
   - **Kill switch:** `revoke-all` ends every session at once.
4. **API.** Every `/api/v1/*` route requires the owner, except the sign-in control routes (`login`, `callback`, `refresh`, `logout`, `resume`). `/healthz` stays public; it carries no weather.
5. **Location.** No anonymous location projection remains. The owner gets the exact point, and anything written to static read models uses the fixed town point (48.09, -122.58).

## Consequences
- **Supersedes ADR-0015 §3** (anonymous read access).
- **Amends ADR-0018 §1:** "public page views never touch the database" becomes "page views never touch the database". The gate runs before the cache, so cached objects reach only verified viewers.
- **Amends ADR-0021:** location privacy no longer depends on rounding. The public repository and docs site still follow ADR-0021's rules for committed files.
- **Cost:** a CloudFront Function invocation plus a KVS read per request. That is effectively $0 at household traffic, since 2M function invocations a month are in the free tier.
- **Cold start:** a first visit after the cookie lapses goes through the Lambda (`resume`), so a cold start can show there.
- **Removal latency:** removing someone from `OWNER_EMAILS` ends their access within 12 h, when their site cookie expires and refresh re-checks the list. `revoke-all` ends it immediately.
