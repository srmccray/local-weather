"""ADR-0020 outbound policy: fixtures mode never reaches a non-loopback host."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from core.outbound import OutboundBlockedError, assert_outbound_allowed, is_loopback

public_hosts = st.sampled_from(
    [
        "api.weather.gov",
        "api.open-meteo.com",
        "api.tidesandcurrents.noaa.gov",
        "8.8.8.8",
        "[2001:db8::1]",
    ]
)
loopback_hosts = st.sampled_from(["localhost", "127.0.0.1", "127.8.9.10", "[::1]", "LOCALHOST"])
schemes = st.sampled_from(["http", "https"])
paths = st.text(alphabet="abcdefghijklmnopqrstuvwxyz/", max_size=20)


@given(schemes, public_hosts, paths)
def test_fixtures_mode_blocks_public_hosts(scheme: str, host: str, path: str) -> None:
    url = f"{scheme}://{host}/{path}"
    assert not is_loopback(url)
    with pytest.raises(OutboundBlockedError, match="blocked in fixtures mode"):
        assert_outbound_allowed("fixtures", url)
    assert_outbound_allowed("live", url)


@given(schemes, loopback_hosts, st.integers(min_value=1, max_value=65535), paths)
def test_loopback_is_always_allowed(scheme: str, host: str, port: int, path: str) -> None:
    url = f"{scheme}://{host}:{port}/{path}"
    assert is_loopback(url)
    assert_outbound_allowed("fixtures", url)
    assert_outbound_allowed("live", url)


def test_unparseable_hosts_are_not_loopback() -> None:
    assert not is_loopback("not a url")
    with pytest.raises(OutboundBlockedError):
        assert_outbound_allowed("fixtures", "not a url")
