# Reference: Owner Sign-In

local-weather is private to its owner: nothing about the weather is shown until the owner has signed in (ADR-0026). CloudFront checks the `lw_site` cookie on every page and read-model request, and the API checks the owner's access token itself. The design is movie-ranking-v2's Stateless Cookie BFF (ADR-0015) over identity-service, with an owner allowlist on top.

## Flow

1. An unsigned request is sent to `GET /api/v1/auth/resume?return_to=<path>`. If a valid refresh cookie is present, resume re-checks `OWNER_EMAILS`, re-mints the session and redirects straight back. Otherwise it continues to `GET /api/v1/auth/login?return_to=<path>`.
2. The API redirects to identity-service `/oauth/authorize` as client `local-weather-web`, with PKCE S256, `idp_hint=google` and scopes `openid profile email offline_access`. The state and code verifier travel in the HMAC-signed `lw_oidc_state` cookie, which lasts 5 minutes and is scoped to `/api/v1/auth`.
3. identity-service sends the browser back to `/api/v1/auth/callback`. The API checks the state, exchanges the code at `/oauth/token`, and verifies the access token offline against the issuer's JWKS (`identity-client`).
4. The token's verified email must be in `OWNER_EMAILS`. If it is not, the callback answers `403` Problem Details and clears any session cookies.
5. Otherwise the browser is redirected to the sanitized `return_to` (relative paths only; anything else becomes `/`) with the session cookies set, including `lw_site`.

## Cookies

| Cookie | HttpOnly | Path | Holds |
|---|---|---|---|
| `lw_access_token` | yes | `/api` | identity-service access token (EdDSA JWT) |
| `lw_refresh_token` | yes | `/api/v1/auth` | refresh token, rotated on each refresh. Widened from `/api/v1/auth/refresh` so `resume` can read it; sign-out clears both paths |
| `lw_site` | yes | `/` | 12 h HS256 site cookie for the edge gate: `{v, iat, exp}` only, no email or subject, `kid` in the header. Re-minted on callback, refresh and resume |
| `csrf_token` | no | `/` | random double-submit value |
| `lw_oidc_state` | yes | `/api/v1/auth` | signed PKCE state during login only |

All cookies are `SameSite=Lax`. They are `Secure` when `COOKIE_SECURE=true`, and always when `ENVIRONMENT=prod`.

## CSRF and refresh

- Every unsafe request (`POST`, `PUT`, `PATCH`, `DELETE`) must send `X-CSRF-Token` equal to the `csrf_token` cookie, or the API answers `403` Problem Details.
- The web client (`web/src/api/session.ts`) adds the header itself. When several requests get `401` at once, it sends a single `POST /api/v1/auth/refresh` and replays all of them.
- A browser with no `csrf_token` cookie never had a session, so the client does not try to refresh it.

## Configuration

| Setting | Default | Notes |
|---|---|---|
| `IDENTITY_ISSUER` | `http://127.0.0.1:8000` | identity-service base URL |
| `IDENTITY_CLIENT_ID` | `local-weather-web` | seeded from identity-service `config/clients.local-weather.json` |
| `IDENTITY_IDP_HINT` | `google` | skips the provider picker |
| `IDENTITY_JWKS_URL` | issuer `/.well-known/jwks.json` | override only when needed |
| `PUBLIC_BASE_URL` | `http://localhost:5173` | builds the callback URL |
| `COOKIE_SECURE` | `false` | forced on in `prod` |
| `BFF_STATE_SIGNING_KEY` | random per process | **required in `prod`** |
| `OWNER_EMAILS` | empty | comma-separated, case-insensitive; empty admits nobody; **required in `prod`** |
| `SITE_SESSION_KEYS` | random per process | `{"active": kid, "keys": {kid: secret}}`; **required in `prod`**; re-read from SSM at most every 5 minutes. Manage it with [`rotate_site_key.py`](../how-to/rotate-the-site-session-key.md) |

`OWNER_EMAILS` is never committed: the repository and docs site are public (ADR-0021). Set it in your git-ignored `.env` locally. Tests use `owner@example.com`. identity-service's service-wide `ALLOWED_EMAILS` is not used for this, so other identity clients are unaffected.

## Secrets in production

Production follows movie-ranking-v2 and identity-service:

- The Lambda receives only `SSM_PARAMETER_PREFIX=/local-weather/prod`.
- At startup, `build_settings()` reads every parameter under that prefix with decryption (`get_parameters_by_path`). It matches names case-insensitively to settings, so `/local-weather/prod/OWNER_EMAILS` becomes `OWNER_EMAILS`.
- Explicit overrides win over SSM, and SSM wins over the environment.
- Settings refuse to start when `ENVIRONMENT=prod` lacks `BFF_STATE_SIGNING_KEY`, `OWNER_EMAILS` or `SITE_SESSION_KEYS`, or when `ENVIRONMENT=local` runs inside Lambda or with an SSM prefix.
- GitHub holds only the AWS deploy and preflight role ARNs. platform-cdk's container function scopes the SSM read grant to `parameter/local-weather/prod/*`.

Create the parameters once, as the owner. Generate the signing key as an unbroken 64-character hex string so it is also safe in a shell `.env` file:

```bash
aws ssm put-parameter --type SecureString --name /local-weather/prod/BFF_STATE_SIGNING_KEY --value "$(openssl rand -hex 32)"
aws ssm put-parameter --type SecureString --name /local-weather/prod/OWNER_EMAILS --value "<your Google address>"
uv run python scripts/rotate_site_key.py init
```

## Sign in locally

1. Run identity-service locally on port 8000. Its dev seed includes `local-weather-web`, whose redirect URIs include `http://localhost:5173/api/v1/auth/callback`.
2. Put your address in `.env` as `OWNER_EMAILS=...`.
3. Run `uv run python scripts/dev.py up` and choose **Owner sign in**.
