"""Pure session helpers for the Stateless Cookie BFF (ADR-0015), ported from movie-ranking-v2.

PKCE S256, safe ``return_to``, the HMAC-signed short-lived OIDC state cookie, and the
owner allowlist check. No I/O: the router in ``auth_bff`` composes these.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets

ACCESS_COOKIE = "lw_access_token"
REFRESH_COOKIE = "lw_refresh_token"
STATE_COOKIE = "lw_oidc_state"
CSRF_COOKIE = "csrf_token"
CSRF_HEADER = "X-CSRF-Token"
STATE_TTL_SECONDS = 300


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def generate_pkce_pair(verifier: str | None = None) -> tuple[str, str]:
    """RFC 7636 S256 ``(code_verifier, code_challenge)``."""
    raw = verifier if verifier is not None else secrets.token_urlsafe(48)
    return raw, b64url(hashlib.sha256(raw.encode("ascii")).digest())


def sanitize_return_to(raw: str | None) -> str:
    """Only single-slash relative paths without control characters; anything else is ``/``."""
    cleaned = (raw or "").strip()
    if not cleaned.startswith("/") or cleaned.startswith(("//", "/\\")):
        return "/"
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        return "/"
    return cleaned


def sign(key: str, encoded: str) -> str:
    return b64url(hmac.new(key.encode(), encoded.encode("ascii"), hashlib.sha256).digest())


def encode_signed_state(
    key: str, *, state: str, code_verifier: str, return_to: str, now_ts: int
) -> str:
    payload = {
        "state": state,
        "code_verifier": code_verifier,
        "return_to": sanitize_return_to(return_to),
        "exp": now_ts + STATE_TTL_SECONDS,
    }
    encoded = b64url(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    return f"{encoded}.{sign(key, encoded)}"


def decode_signed_state(key: str, token: str, *, now_ts: int) -> dict[str, str]:
    """Verify signature and expiry; any tampering or expiry raises ``ValueError``."""
    encoded, dot, signature = token.partition(".")
    if not dot or "." in signature:
        raise ValueError("malformed state token")
    if not hmac.compare_digest(signature, sign(key, encoded)):
        raise ValueError("invalid state token signature")
    try:
        data = json.loads(base64.urlsafe_b64decode(encoded + "=="))
        expires = int(data["exp"])
        values = {name: str(data[name]) for name in ("state", "code_verifier", "return_to")}
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError("corrupt state token payload") from exc
    if expires < now_ts:
        raise ValueError("expired state token")
    return {**values, "return_to": sanitize_return_to(values["return_to"])}


def csrf_matches(cookie: str | None, header: str | None) -> bool:
    return bool(cookie) and bool(header) and hmac.compare_digest(str(cookie), str(header))


def is_owner(email: str | None, owners: frozenset[str]) -> bool:
    """Exact, case-insensitive allowlist match. An empty allowlist admits nobody."""
    return bool(email) and str(email).strip().lower() in owners
