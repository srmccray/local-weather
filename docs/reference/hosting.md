# Reference: Hosting (WeatherStack)

`infra/` is a CDK v2 TypeScript app composed only from platform-cdk factories, pinned by 40-character SHA (ADR-0017). The pin is v0.3.0, `b3900b491948b3d6d7b0faae8d7cea85842a218b`, and the stack uses platform-cdk defaults with no `ids` overrides.

| Stack | Deployed by | Contents |
|---|---|---|
| `LocalWeatherStack` | `deploy.yml` on `main` | Site bucket, raw archive bucket, ECR `local-weather-api`, ARM64 container Lambda `local-weather-api` with a `live` alias, HTTP API, CloudFront at `weather.stephenmccray.com` (ACM certificate plus Route 53 alias records), `ApiMonitoring` alarms plus the collector alarms ([collector](collector.md#metrics-and-alarms)), the `collect` schedule, and the standard outputs |
| `LocalWeatherStackOidcRoles` | by hand, once ([deploy](../how-to/deploy-to-aws.md)) | GitHub OIDC deploy and preflight roles, trusted only by `repo:srmccray/local-weather:*` |

## Runtime

- **Image:** the root `Dockerfile` builds on the Lambda Python 3.13 base, pinned by digest. Dependencies are installed from `uv export --require-hashes`, and `identity-client` is installed by SHA. The entrypoint is `lambda_handler.handler`.
- **Cold start (TASK-0045, measured 2026-12-25):** the image ships compiled bytecode. Dependencies are compiled by `uv pip install --compile-bytecode`, and `src` and the handler by `compileall`. Lambda's filesystem is read-only, so without bytecode every cold start recompiled all 1,283 modules.
  - Importing `lambda_handler` on a read-only container took 1.0 s before and 0.29 s after.
  - Production `Init Duration` at 512 MB was 3.0–5.5 s before.
  - The image is 245 MB. The first request after a new image is published is slower, while Lambda caches the image.
  - The duplicate `botocore` (31 MB, also in the base image) stays, so production runs the version pinned in `uv.lock`.
- **Events:** HTTP events go through Mangum to the FastAPI app. A scheduled event shaped `{"job": "<name>"}` runs a job from `composition.jobs`. An unknown job raises, so a mis-targeted schedule fails loudly and lands in its dead-letter queue. `heartbeat` answers without touching the database.
- **Size:** 1024 MB and a 90 s timeout. API Gateway still cuts HTTP requests at 30 s, so only scheduled jobs use the extra headroom.
- **Raw archive:** a private, TLS-only, retained bucket (output `ArchiveBucketName`). Provider payloads go under `raw/` and move to Glacier Instant Retrieval after 90 days. They never expire, because they are the replayable record (ADR-0018 §2, ADR-0023).
- **Collector permissions:** only these, with no wildcard resources:
  - `s3:PutObject` and `s3:GetObject` on the archive's `raw/*`
  - `s3:ListBucket` on the archive, limited to that prefix
  - `s3:PutObject` on the site bucket's `data/*` (read models)
  - `cloudfront:CreateInvalidation` on this distribution
- **Configuration:** the function gets `ENVIRONMENT=prod`, `SSM_PARAMETER_PREFIX=/local-weather/prod/`, `IDENTITY_ISSUER`, `PUBLIC_BASE_URL` and `ARCHIVE_URL=s3://<archive bucket>` (keys already start with `raw/`). Everything secret comes from SSM SecureStrings under the prefix ([owner sign-in](owner-sign-in.md#secrets-in-production)):
  - `DATABASE_URL` and `DATABASE_URL_UNPOOLED` (Neon project `local-weather`, `aws-us-east-1`)
  - `BFF_STATE_SIGNING_KEY`
  - `OWNER_EMAILS`
  - `SITE_SESSION_KEYS` ([rotate the site-session key](../how-to/rotate-the-site-session-key.md))
  - optionally the precise `HOME_*` values ([home location](../how-to/configure-the-home-location.md))
- **Database URLs:** Neon's libpq URL (`postgresql://…?sslmode=require&channel_binding=require`) is translated by `core.database_url.to_async_url` into `postgresql+asyncpg://…?ssl=require`. The store, migrations and scripts all share that rule.

## Sign-in gate

The site is private (ADR-0026). `createEdgeRouting` gets platform-cdk's opt-in `viewerGate`:

| Setting | Value |
|---|---|
| Cookie | `lw_site`, the 12 h HS256 cookie the API mints at sign-in ([owner sign-in](owner-sign-in.md#cookies)) |
| Unsigned page request | `302` to `/api/v1/auth/resume?return_to=<path and query>`, `Cache-Control: no-store` |
| Unsigned `/data/*` read model | `401`, `Cache-Control: no-store` |
| Ungated behaviours | `/api/*` and `/healthz` (the API checks the owner itself) |
| Signing keys | the `ViewerGateKeys` CloudFront KeyValueStore, output `SiteKeyValueStoreArn`, written only by `scripts/rotate_site_key.py`. The Lambda role has no access to it |

- **Before the cache.** The gate runs on viewer-request, so cached objects reach only verified viewers, and page views still never touch the database (ADR-0018).
- **Single function.** On the default behaviour, the gate and the SPA rewrite are one composed CloudFront Function, because a behaviour allows only one viewer-request function.
- **No bypass.** The site bucket is reachable only through OAC.
- **Cost.** One function invocation and one KeyValueStore read per request: $0.10 and $0.03 per million, with 2M function invocations a month in the CloudFront free tier. At household traffic, that is effectively $0.
- **Tests.** `infra/tests/edge-gate.test.ts` runs the synthesized function against the cookie the Python minter produces (`tests/fixtures/site_cookie_golden.json`).

### The PWA behind the gate (TASK-0020)

- **Manifest.** Browsers fetch a web app manifest without cookies unless the link says otherwise. Behind the gate, that fetch would get the `302`, so `index.html` links it with `crossorigin="use-credentials"`. The icons are fetched by the page, so they carry `lw_site`.
- **Caching.** `/sw.js`, `/manifest.webmanifest` and `/icons/*` keep their names, so the deploy uploads them with `Cache-Control: no-cache` through platform-ci's `static-revalidate-paths` input (v0.6.0, TASK-0055). Browsers revalidate them on every load, and a changed icon needs no rename. Hashed `/assets/*` stay `public, max-age=31536000, immutable`, and every deploy invalidates `/*` at the edge. To add another unhashed file, append its path to `static-revalidate-paths` in `.github/workflows/deploy.yml`.
- **No platform-cdk change.** The gate's behaviour is unchanged.

## Security headers (TASK-0053)

`createEdgeRouting` gets platform-cdk's opt-in `securityHeaders` (v0.4.0), so one CloudFront response headers policy covers every behaviour: pages, `/data/*`, `/api/*` and `/healthz`.

| Header | Value |
|---|---|
| `Content-Security-Policy` | the policy in `infra/csp.json`, enforced since 2026-12-27 after a report-only deploy showed no violations on the live dashboard. Setting `reportOnly` to `true` sends it as `Content-Security-Policy-Report-Only` instead |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `X-Frame-Options` | `DENY` (and `frame-ancestors 'none'`) |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |

**One policy file.** `infra/csp.json` holds the directives. It lives under `infra/` because the deploy runs the CDK stage only when `infra/**` changes, and the policy is read at synth time. `infra/lib/weather-stack.ts` (`sitePolicy`) and the Vite dev and preview servers (`web/csp.ts`) all read it, so the headers a test sees are the ones prod sends. The servers always enforce it, whatever `reportOnly` says.

**Adding an origin.**
1. Add it to the narrowest directive in `infra/csp.json`, such as `img-src` for images or `connect-src` for `fetch`.
2. Run the e2e suite. Any test whose page loads from an origin the policy does not allow fails with the blocked directive.
3. For a risky change, set `reportOnly` to `true`, deploy, check the browser console on prod, then set it back.

`src/csp.test.ts` rejects unknown directives, `'unsafe-*'` keywords, wildcards, and any inline `<script>` or `<style>` in `index.html`.

## Read models

The Lambda gets `READ_MODEL_URL=s3://<site bucket>/data` and `DISTRIBUTION_ID`. Both are set after the edge is created, because the distribution only exists then. Its role may `s3:PutObject` on `data/*` in the site bucket and `cloudfront:CreateInvalidation` on that one distribution (US-0043). Each file is served `public, max-age=60, must-revalidate` behind the sign-in gate, where an unsigned `/data/*` request answers `401`. Each publishing run creates one `/data/*` invalidation. A wildcard counts as a single path, so hourly runs make about 720 a month, under the 1,000 free paths. See [the collector reference](collector.md#read-models) for the documents.

The Lambda also gets `ALARM_TOPIC_ARN`, the monitoring topic that the CloudWatch alarms use, and may `sns:Publish` to that topic only (TASK-0110). The collector sends its failure alarms there, so they reach the same email subscription.

## Schedule

`createScheduledInvocation` creates the hourly `collect` schedule: `rate(1 hour)`, payload `{"job": "collect"}`, with two retries and an encrypted dead-letter queue. It targets the `live` alias.

It is **enabled** since TASK-0011 registered the `collect` job ([collector](collector.md)).

A third schedule, `alerts`, runs `rate(15 minutes)` with payload `{"job": "alerts"}` under the same flag (TASK-0033). That is 96 short invocations a day. They wake Neon only when the active alert set changes, because the role may `s3:GetObject` the published `data/alerts.json` and compare digests ([alert poller](collector.md#alert-poller)).

A fourth 15-minute schedule, `nowcast`, sends `{"job": "nowcast"}` under the same flag (TASK-0088, ADR-0030). It never opens a database connection and never invalidates CloudFront ([nowcast job](collector.md#nowcast-job)).

A fifth schedule, `verify`, runs `cron(30 11 * * ? *)` with payload `{"job": "verify"}` under the same flag (TASK-0057). It scores stored forecasts against the airport observations once a night and publishes `data/verification.json` ([verification](verification.md)).

A fourth schedule, `history`, runs `cron(45 11 * * ? *)` with payload `{"job": "backfill"}` under the same flag (TASK-0016). It tops up ERA5 and the Greenbank gauge once a day ([history backfill](collector.md#history-backfill)).

The catch-up schedule, `collect-catch-up` (TASK-0109, ADR-0033 §4), runs `cron(5 * * * ? *)` with payload `{"job": "collect", "catch_up": true}` and the same `collectScheduleEnabled` flag. It runs only the sources that are due and whose newest ledger run failed, so on a good hour it reads the ledger and stops without calling any provider.

A second schedule, `prune`, runs `cron(15 11 * * ? *)` in UTC, which is 03:15 Pacific standard time and 04:15 in summer. Its payload is `{"job": "prune"}`, and the same `collectScheduleEnabled` flag turns it on. It compacts forecast vintages older than 30 days in its own invocation, so the database wakes for it once a day ([retention](observation-store.md#forecast-retention)). To run a collection by hand:

```bash
aws lambda invoke --function-name local-weather-api:live --payload '{"job":"collect"}' \
  --cli-binary-format raw-in-base64-out /dev/stdout
```

## Health and canary

- `GET /healthz` never touches the database. `GET /healthz?check_db=true` runs `SELECT 1` and adds `"db": "ok"`, or answers `503` with `"db": "error"`.
- After each release, `deploy.yml` runs the live smoke check with `--check-db` and `smoke-spa-expect-redirect: /api/v1/auth/resume`, so `/` must redirect to sign-in. The smoke check fails if the gate ever disappears. The live alias rolls back if it fails.
- `canary.yml` makes the same redirect check. It probes every hour at :23, but checks the database only at 15:00 UTC (`check-db-mode: daily-hour`), so hourly probes never wake Neon.

## Deploy pipeline

`deploy.yml` is a thin caller of platform-ci's `reusable-deploy-serverless.yml` at the pinned SHA. On a push to `main` that touches the runtime, `infra/`, `web/` or `alembic.ini`, it runs:

1. `cdk deploy LocalWeatherStack`.
2. `alembic upgrade head` against `DATABASE_URL_UNPOOLED`. It runs when `src/observations/migrations/**` or `alembic.ini` changed (`migrations-dir`, platform-ci v0.4.0), and on every manual dispatch.
3. The SPA sync to S3, with two-tier caching. It runs with `--delete` and `static-exclude-args: --exclude "data/*"`, so it never removes the collector's read models.
4. The image build, an offline container smoke test and a Trivy scan.
5. The ECR push, a new version and the `live` alias move, then a CloudFront invalidation.
6. The live smoke check.

Pull requests that touch `infra/` get an IAM-simulation preflight against the live stack. Both `ENABLE_CDK_DEPLOY` and `ENABLE_SMOKE_CHECK` are repository variables, and they default to off until the bootstrap is done.
