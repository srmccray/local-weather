---
id: '0010'
title: "Private Site: Sign In Before Any Weather Is Shown"
status: Accepted
created: 2026-12-25
target_persona: Wren
component: composition
---

# PRD-0010 — Private Site: Sign In Before Any Weather Is Shown

## Who this is for

- **Wren**: the owner wants the whole site private, not just the owner-only panels inside a public dashboard.
- **Owner only (decided 2026-12-25)**: the allow-list is just the owner for now. Adding someone later is configuration only (`OWNER_EMAILS` and identity-service `ALLOWED_EMAILS`), with no code change.

## What the person cannot do today

- weather.stephenmccray.com renders the dashboard to anyone, and sign-in is an optional extra (ADR-0015 §3; PRD-0003 "guests need no account").
- The planned static read models (`/data/*.json`, TASK-0031) would be fetchable by anyone who knows the URL, as would `GET /api/v1/observations`.
- The anonymous `/api/v1/location` returns the house point rounded to 2 decimals (~1 km). That is coarse, but it is still derived from the home.

## What good looks like

1. An anonymous visitor to any page is sent straight to Google sign-in through identity-service. Nothing about the weather, and no read model or API data, is served first.
2. A signed-in owner still gets the edge-fast dashboard: cached HTML and JSON from CloudFront, with no Lambda or database call on a page view (ADR-0018 holds).
3. `/healthz` stays public for monitoring. The sign-in routes stay reachable.

## Research: where the gate can live (2026-12-25)

| Option | How it works | Verdict |
|---|---|---|
| **A. CloudFront Function + KeyValueStore (recommended)** | A `cloudfront-js-2.0` viewer-request function verifies a short HS256 site cookie (`lw_site`) against keys in a KeyValueStore. Unsigned page requests get `302` to `/api/v1/auth/resume?return_to=…`, which falls back to `/login`, unsigned JSON gets `401`, and verified requests get today's SPA rewrite. It runs before the cache on the default and cached behaviours, but not on `/api/*` or `/healthz`. | Sub-millisecond, with no origin call or cold start. Costs fractions of a cent at household traffic. AWS publishes this exact pattern (KVS-backed HS256 JWT check). Needs an upstream platform-cdk change, because the SPA function is fixed today. |
| B. Lambda@Edge verifying the identity-service RS256 token | Verify the access token itself at the edge, with the JWKS cached | Region-pinned replication, cold starts, a JWKS fetch, per-request cost several times A's, and the access cookie is scoped to `/api`. Rejected. |
| C. CloudFront signed cookies (trusted key groups) | The BFF issues CloudFront policy cookies, and CloudFront enforces them natively | No code at the edge, but an unsigned request gets a bare `403`: no redirect without a distribution-wide custom error page, which would also mask S3 errors. It also needs RSA key-pair groups and re-issuing. Viable fallback. |
| D. Serve everything through the Lambda | Move the SPA and read models behind FastAPI auth | Every page view runs the Lambda (the first one hits the 14.5 s cold start) and loses the CDN. Contradicts ADR-0018. Rejected. |
| E. Client-side gate only | The SPA hides itself until `/me` answers | Not security: the static JSON and HTML stay public. Kept only as the second line behind A (TASK-0040). |

**Key facts behind A:**
- CloudFront Functions runtime 2.0 supports `crypto.createHmac` and KeyValueStore, but has no RSA support. The edge therefore cannot verify identity-service's RS256 tokens, and the site mints its own HMAC cookie, which carries no email or subject.
- A behaviour allows only one viewer-request function, so the gate and the SPA rewrite must be one composed function.
- The S3 origin is OAC-only, so the bucket cannot be read around the gate. The API Gateway URL can be called directly, so the API must also enforce the session itself (TASK-0039).
- platform-ci's smoke check requires `/` to be `200` HTML and follows redirects. A gated site would either fail every deploy or pass by accident on Google's sign-in page, so it needs an explicit "expect redirect" mode (TASK-0037).
- Revocation: rotating the KVS key ends every session at once. Removing a person from the allow-list ends their access when their 12 h site cookie expires, because refresh re-checks the allow-list.

## Proposed decision

To be recorded as ADR-0026 by TASK-0038 (ADR-0025 went to tagged releases):
- Gate the whole site with option A.
- Supersede ADR-0015 §3 (anonymous public read models).
- Amend ADR-0018 §1: "public page views" becomes "page views".
- Amend ADR-0021: no anonymous location projection remains, and read models use the fixed town point.

## What this does not do

- Multiple roles or per-person permissions: anyone allow-listed sees everything.
- Making the GitHub repository or the docs site private. Both stay public, so ADR-0021's rules for committed files still apply.
- Hiding that the site exists or that it is for Greenbank, WA.

## Checkable Outcomes

1. An anonymous request to `/`, any SPA route or `/data/*` returns `302` to the login route (pages) or `401` (JSON), with no weather data in the body.
2. An anonymous call to any `/api/v1/*` route except sign-in returns `401`, including through the `execute-api` URL.
3. A signed-in owner's second dashboard load is served from the CloudFront cache with no Lambda invocation.
4. Deploy and canary smoke checks pass against the gated site, and fail if the gate disappears.

## Delivery

The changes go out in this order:
1. **Upstream, first:** TASK-0036 (platform-cdk 0.3.0) and TASK-0037 (platform-ci).
2. **One local PR group:** TASK-0038, TASK-0039, TASK-0040 and TASK-0041, because TASK-0039 on its own would break the anonymous dashboard before the gate exists.

Ideally this lands before TASK-0031, so the read models are never public. Existing candidates to adjust at refinement:
- TASK-0031 and US-0031: change "loaded anonymously" to "loaded by a signed-in owner".
- TASK-0020: the service worker must not cache redirects or `401`.
- TASK-0017: the read model's location is the town point.

## Decisions (owner, 2026-12-25)

1. **Owner only.** `OWNER_EMAILS` holds just the owner. Family access is deferred, and needs no code when wanted.
2. **The site cookie lasts 12 h** and is silently re-minted on every refresh.
3. **Silent resume:** the edge redirects an expired or missing `lw_site` to `GET /api/v1/auth/resume?return_to=…`. When a valid refresh token is present, resume re-checks the allow-list, re-mints the access and site cookies, and redirects back. Only when there is no usable refresh token does it fall through to the full OIDC `/login`. The refresh cookie's path widens from `/api/v1/auth/refresh` to `/api/v1/auth` so `resume` receives it.

## Linked User Stories

- [`US-0036`](../../user_stories/accepted/us-0036-upstream-platform-cdk-gate-the-cloudfront-distribu.md), [`US-0037`](../../user_stories/accepted/us-0037-upstream-platform-ci-smoke-check-and-canary-suppor.md), [`US-0038`](../../user_stories/accepted/us-0038-mint-a-site-session-cookie-at-sign-in-that-the-edg.md), [`US-0039`](../../user_stories/accepted/us-0039-require-a-signed-in-owner-on-every-api-route-excep.md), [`US-0040`](../../user_stories/accepted/us-0040-gate-the-web-app-on-the-session-instead-of-renderi.md), [`US-0041`](../../user_stories/accepted/us-0041-put-weatherstephenmccraycom-behind-the-sign-in-gat.md)
- [`US-0052`: Upstream platform-cdk: security response headers on the edge](../../user_stories/accepted/us-0052-upstream-platform-cdk-security-response-headers-on.md)
- [`US-0053`: Enforce a Content Security Policy on the site](../../user_stories/accepted/us-0053-enforce-a-content-security-policy-on-the-site.md)

## Implementing Backlog Tasks

- [`TASK-0036`: Upstream platform-cdk: add an opt-in site-session gate to createEdgeRouting](../../backlog/complete/0036-upstream-platform-cdk-add-an-opt-in-site-session-g.md)
- [`TASK-0037`: Upstream platform-ci: smoke-check and canary support for sign-in-gated sites](../../backlog/complete/0037-upstream-platform-ci-smoke-check-and-canary-suppor.md)
- [`TASK-0038`: Mint an edge-verifiable site-session cookie at sign-in, refresh and sign-out](../../backlog/complete/0038-mint-an-edge-verifiable-site-session-cookie-at-sig.md)
- [`TASK-0039`: Require a signed-in owner on every API route except sign-in and health](../../backlog/complete/0039-require-a-signed-in-owner-on-every-api-route-excep.md)
- [`TASK-0040`: Gate the web app on the session instead of rendering anonymously](../../backlog/complete/0040-gate-the-web-app-on-the-session-instead-of-renderi.md)
- [`TASK-0041`: Put weather.stephenmccray.com behind the sign-in gate](../../backlog/complete/0041-put-weatherstephenmccraycom-behind-the-sign-in-gat.md)

## Sources

- [CloudFront Functions JavaScript runtime 2.0](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/functions-javascript-runtime-20.html)
- [CloudFront KeyValueStore](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/kvs-with-functions.html)
- [Validate a simple token in a CloudFront Functions viewer request](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/example_cloudfront_functions_kvs_jwt_verify_section.html)
