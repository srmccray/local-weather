"""ADR-0009 properties for core.database_url.to_async_url."""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

import pytest
from hypothesis import given
from hypothesis import strategies as st

from core.database_url import LIBPQ_ONLY, SSL_MODES, to_async_url

NEON = "postgresql://u:p%40ss@ep-x.us-east-1.aws.neon.tech/weather?sslmode=require&channel_binding=require"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (NEON, "postgresql+asyncpg://u:p%40ss@ep-x.us-east-1.aws.neon.tech/weather?ssl=require"),
        ("postgres://u@h:5433/db", "postgresql+asyncpg://u@h:5433/db"),
        ("postgresql+asyncpg://u@h/db?ssl=disable", "postgresql+asyncpg://u@h/db?ssl=disable"),
        (
            "postgresql+psycopg://u@h/db?sslmode=verify-full",
            "postgresql+asyncpg://u@h/db?ssl=verify-full",
        ),
        (
            "postgresql://u@h/db?sslmode=require&ssl=prefer",
            "postgresql+asyncpg://u@h/db?ssl=prefer",
        ),
        (
            "postgresql://u@h/db?sslmode=bogus&application_name=lw",
            "postgresql+asyncpg://u@h/db?application_name=lw",
        ),
        (
            "postgresql://u@h/db?options=-c%20x&target_session_attrs=any",
            "postgresql+asyncpg://u@h/db",
        ),
        ("  sqlite+aiosqlite:///./.local/weather.db ", "sqlite+aiosqlite:///./.local/weather.db"),
        ("mysql://u@h/db?sslmode=require", "mysql://u@h/db?sslmode=require"),
    ],
)
def test_examples(raw: str, expected: str) -> None:
    assert to_async_url(raw) == expected


keys = st.sampled_from(sorted(LIBPQ_ONLY | {"application_name", "connect_timeout", "ssl"}))
values = st.text(alphabet="abcdefghij-0123456789", max_size=8)
modes = st.sampled_from(sorted(SSL_MODES))


@given(
    st.sampled_from(["postgres", "postgresql", "postgresql+asyncpg"]),
    st.lists(st.tuples(keys, values), max_size=5),
    modes,
)
def test_postgres_urls_become_asyncpg_without_libpq_options(
    scheme: str, pairs: list[tuple[str, str]], mode: str
) -> None:
    query = "&".join(f"{k}={v}" for k, v in [*pairs, ("sslmode", mode)])
    out = urlsplit(to_async_url(f"{scheme}://u:p@host:5432/db?{query}"))
    params = parse_qs(out.query, keep_blank_values=True)
    assert (
        out.scheme == "postgresql+asyncpg" and out.netloc == "u:p@host:5432" and out.path == "/db"
    )
    assert not set(params) & LIBPQ_ONLY
    explicit_ssl = [v for k, v in pairs if k == "ssl"]
    assert params["ssl"] == (explicit_ssl or [mode])
    assert to_async_url(to_async_url(f"{scheme}://u:p@host:5432/db?{query}")) == to_async_url(
        f"{scheme}://u:p@host:5432/db?{query}"
    )
