"""Normalize database URLs for SQLAlchemy's async drivers (ADR-0018).

Neon hands out libpq URLs (``postgresql://…?sslmode=require&channel_binding=require``).
asyncpg rejects libpq-only query options, so they are translated or dropped here and
every caller (store, migrations, scripts) shares one rule.
"""

from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ASYNC_POSTGRES = "postgresql+asyncpg"
POSTGRES_SCHEMES = frozenset({"postgres", "postgresql", "postgresql+asyncpg", "postgresql+psycopg"})
# libpq-only options asyncpg does not understand; TLS is carried by ``ssl`` instead.
LIBPQ_ONLY = frozenset({"sslmode", "channel_binding", "options", "target_session_attrs"})
SSL_MODES = frozenset({"disable", "allow", "prefer", "require", "verify-ca", "verify-full"})


def to_async_url(url: str) -> str:
    """Return ``url`` usable by ``create_async_engine``; non-Postgres URLs pass through."""
    parts = urlsplit(url.strip())
    if parts.scheme not in POSTGRES_SCHEMES:
        return url.strip()
    query = parse_qsl(parts.query, keep_blank_values=True)
    # libpq honours the last occurrence of a repeated option, as dict() does.
    sslmode = dict(query).get("sslmode")
    kept = [(key, value) for key, value in query if key not in LIBPQ_ONLY]
    if sslmode in SSL_MODES and not any(key == "ssl" for key, _ in kept):
        kept.append(("ssl", sslmode))
    return urlunsplit((ASYNC_POSTGRES, parts.netloc, parts.path, urlencode(kept), parts.fragment))
