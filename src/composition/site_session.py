"""Edge-verifiable site-session cookie (ADR-0026, TASK-0038). Pure: no I/O.

``lw_site`` is a compact HS256 JWS that platform-cdk's ``viewerGate`` CloudFront Function
verifies against a KeyValueStore keyed by ``kid``. The edge does
``crypto.createHmac('sha256', <KVS string>)``, so secrets are printable strings whose UTF-8
bytes are the HMAC key. The payload is ``{v, iat, exp}`` only: it identifies nobody.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

SITE_COOKIE = "lw_site"
SITE_TTL_SECONDS = 12 * 60 * 60
KID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
KID_TIME_FORMAT = "%Y%m%d%H%M"


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(segment: str) -> bytes:
    return base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))


def segment(value: dict[str, object]) -> str:
    return b64url(json.dumps(value, separators=(",", ":")).encode("utf-8"))


def signature(secret: str, signing_input: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256)
    return b64url(digest.digest())


@dataclass(frozen=True)
class SiteKeyRing:
    """``kid`` -> secret, plus the ``active`` kid used for minting. Secrets never repr."""

    active: str
    keys: dict[str, str] = field(repr=False)

    def __post_init__(self) -> None:
        if not self.keys:
            raise ValueError("site key ring has no keys")
        for kid, secret in self.keys.items():
            if not KID_PATTERN.match(kid):
                raise ValueError(f"invalid site key id {kid!r}")
            if not secret:
                raise ValueError(f"site key {kid!r} is empty")
        if self.active not in self.keys:
            raise ValueError(f"active site key {self.active!r} is not in the ring")

    @classmethod
    def parse(cls, raw: str) -> SiteKeyRing:
        """Parse ``{"active": kid, "keys": {kid: secret}}``; anything else raises ValueError."""
        try:
            data = json.loads(raw)
            active, keys = data["active"], data["keys"]
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError("SITE_SESSION_KEYS is not a valid key ring") from exc
        if not isinstance(active, str) or not isinstance(keys, dict):
            raise ValueError("SITE_SESSION_KEYS is not a valid key ring")
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in keys.items()):
            raise ValueError("SITE_SESSION_KEYS is not a valid key ring")
        return cls(active=active, keys=dict(keys))

    def dump(self) -> str:
        return json.dumps({"active": self.active, "keys": self.keys}, sort_keys=True)

    @classmethod
    def generate(cls, now: datetime) -> SiteKeyRing:
        kid = new_kid(now)
        return cls(active=kid, keys={kid: new_secret()})

    def rotated(self, now: datetime) -> SiteKeyRing:
        """A new active kid; every existing kid stays so live cookies keep verifying."""
        kid = new_kid(now)
        return SiteKeyRing(active=kid, keys={**self.keys, kid: new_secret()})

    def retired(self, now: datetime, older_than: timedelta) -> SiteKeyRing:
        """Drop inactive kids created more than ``older_than`` before ``now``."""
        keep = {
            kid: secret
            for kid, secret in self.keys.items()
            if kid == self.active or not created_before(kid, now - older_than)
        }
        return SiteKeyRing(active=self.active, keys=keep)


def new_kid(now: datetime) -> str:
    return f"{now.astimezone(UTC).strftime(KID_TIME_FORMAT)}-{secrets.token_hex(3)}"


def new_secret() -> str:
    return secrets.token_urlsafe(32)


def kid_created_at(kid: str) -> datetime | None:
    stamp, dash, _ = kid.partition("-")
    if not dash:
        return None
    try:
        return datetime.strptime(stamp, KID_TIME_FORMAT).replace(tzinfo=UTC)
    except ValueError:
        return None


def created_before(kid: str, cutoff: datetime) -> bool:
    """Kids without a parseable timestamp count as old, so retire can always clean them."""
    created = kid_created_at(kid)
    return created is None or created <= cutoff


def mint(ring: SiteKeyRing, now_ts: int, ttl: int = SITE_TTL_SECONDS) -> str:
    header = segment({"alg": "HS256", "kid": ring.active})
    payload = segment({"v": 1, "iat": now_ts, "exp": now_ts + ttl})
    signing_input = f"{header}.{payload}"
    return f"{signing_input}.{signature(ring.keys[ring.active], signing_input)}"


def verify(token: str, ring: SiteKeyRing, now_ts: float) -> bool:
    """The edge gate's checks, in order: shape, alg, kid, exp, then the HMAC."""
    parts = token.split(".")
    if len(parts) != 3:
        return False
    try:
        header = json.loads(b64url_decode(parts[0]))
        payload = json.loads(b64url_decode(parts[1]))
    except (ValueError, UnicodeDecodeError):
        return False
    if not isinstance(header, dict) or header.get("alg") != "HS256":
        return False
    kid = header.get("kid")
    if not isinstance(kid, str) or kid not in ring.keys:
        return False
    exp = payload.get("exp") if isinstance(payload, dict) else None
    if isinstance(exp, bool) or not isinstance(exp, int | float) or exp <= now_ts:
        return False
    expected = signature(ring.keys[kid], f"{parts[0]}.{parts[1]}")
    return hmac.compare_digest(expected, parts[2])
