# How-To: Rotate the Site-Session Key

The `lw_site` cookie that unlocks weather.stephenmccray.com at the edge (ADR-0026) is signed with a key ring. SSM `/local-weather/prod/SITE_SESSION_KEYS` is the source of truth, and the CloudFront KeyValueStore holds the same kids for the edge gate. `scripts/rotate_site_key.py` keeps the two in step, and prints kids only, never secrets.

Run every command as the owner, with an AWS profile that can write SSM under `/local-weather/prod/` and the KeyValueStore. The deploy role does not need these rights. The KeyValueStore ARN comes from the stack's `SiteKeyValueStoreArn` output, or pass it with `--kvs-arn`.

| Command | What it does |
|---|---|
| `init` | Creates `SITE_SESSION_KEYS` with one generated kid. Refuses if it already exists. |
| `sync` | Puts every SSM kid into the KeyValueStore and removes kids SSM no longer has. Run it after the first gated deploy. |
| `rotate` | Adds a new kid to the KeyValueStore, **then** makes it active in SSM. Existing cookies keep working. |
| `retire --older-than 13h` | Drops inactive kids older than 13 h from SSM, then from the KeyValueStore. |
| `revoke-all` | Kill switch: rotates, then retires every other kid at once. Every session, including yours, must sign in again. |
| `status` | Lists the active kid, the SSM kids and the edge kids. |

## Routine rotation

```bash
uv run python scripts/rotate_site_key.py rotate
# at least 13 hours later (12 h cookie lifetime + 5 min Lambda reload + margin):
uv run python scripts/rotate_site_key.py retire --older-than 13h
```

The Lambda re-reads `SITE_SESSION_KEYS` at most every 5 minutes, so new cookies use the new kid shortly after `rotate`.

## Suspected leak

```bash
uv run python scripts/rotate_site_key.py revoke-all
```

The edge rejects old cookies as soon as the KeyValueStore update propagates, usually within seconds. Signing in again mints a cookie with the new kid, which may take up to 5 minutes while warm Lambdas reload the key ring.

To shut out one person instead, remove them from `OWNER_EMAILS`. Their access ends when their site cookie expires, within 12 h. Follow up with `revoke-all` to end it at once.
