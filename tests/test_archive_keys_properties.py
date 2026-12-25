"""ADR-0009 properties for ingestion.archive_keys."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ingestion.archive_keys import (
    archive_key,
    day_prefix,
    day_prefixes,
    parse_key,
    parse_since,
    validate_provider,
)

offsets = st.builds(
    timezone, st.timedeltas(min_value=timedelta(hours=-14), max_value=timedelta(hours=14))
)
instants = st.datetimes(
    min_value=datetime(2000, 1, 2), max_value=datetime(9998, 12, 30), timezones=offsets
)


@given(st.sets(instants.map(lambda d: d.astimezone(UTC)), max_size=40))
def test_keys_sort_chronologically_and_are_unique(moments: set[datetime]) -> None:
    keys = [archive_key("nws", m) for m in sorted(moments)]
    assert sorted(keys) == keys
    assert len(set(keys)) == len(moments)


@given(instants)
def test_parse_key_inverts_archive_key(moment: datetime) -> None:
    key = archive_key("open-meteo", moment)
    utc = moment.astimezone(UTC)
    assert key.startswith(f"raw/open-meteo/{utc:%Y/%m/%d}/")
    assert key.endswith(".json.gz")
    assert parse_key(key) == ("open-meteo", utc)
    assert key.startswith(day_prefix("open-meteo", moment))


def test_key_format() -> None:
    at = datetime(2026, 12, 24, 15, 5, 9, 1234, tzinfo=timezone(timedelta(hours=-8)))
    assert archive_key("nws", at) == "raw/nws/2026/12/24/20261224T230509.001234Z.json.gz"


@pytest.mark.parametrize(
    "key",
    [
        "raw/nws/2026/12/24/x.json",
        "raw/nws/2026/12/24/20261224T230509.001234Z.json",
        "logs/nws/2026/12/24/20261224T230509.001234Z.json.gz",
        "raw/nws/2026/12/24",
    ],
)
def test_malformed_keys_are_rejected(key: str) -> None:
    with pytest.raises(ValueError, match="not an archive key"):
        parse_key(key)


def test_non_canonical_keys_are_rejected() -> None:
    with pytest.raises(ValueError, match="not a canonical archive key"):
        parse_key("raw/nws/2026/12/25/20261224T230509.001234Z.json.gz")
    with pytest.raises(ValueError, match="invalid provider"):
        parse_key("raw/Bad/2026/12/24/20261224T230509.001234Z.json.gz")


@pytest.mark.parametrize("name", ["", "NWS", "-nws", "n w s", "a" * 33, "nws/raw"])
def test_invalid_providers(name: str) -> None:
    with pytest.raises(ValueError, match="invalid provider"):
        validate_provider(name)


def test_valid_providers() -> None:
    assert validate_provider("nws") == "nws"
    assert validate_provider("a" * 32) == "a" * 32
    assert validate_provider("0-open-meteo") == "0-open-meteo"


def test_naive_timestamps_are_rejected() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        archive_key("nws", datetime(2026, 12, 24))


@given(instants, st.integers(min_value=0, max_value=60))
def test_day_prefixes_cover_every_day_inclusive(start: datetime, days: int) -> None:
    end = start + timedelta(days=days)
    prefixes = day_prefixes("nws", start, end)
    first, last = start.astimezone(UTC).date(), end.astimezone(UTC).date()
    assert len(prefixes) == (last - first).days + 1
    assert prefixes == sorted(prefixes) and len(set(prefixes)) == len(prefixes)
    assert prefixes[0] == day_prefix("nws", start) and prefixes[-1] == day_prefix("nws", end)


def test_day_prefixes_empty_when_reversed() -> None:
    now = datetime(2026, 12, 24, tzinfo=UTC)
    assert day_prefixes("nws", now, now - timedelta(days=1)) == []


NOW = datetime(2026, 12, 24, 12, tzinfo=UTC)


@given(st.integers(min_value=0, max_value=10_000))
def test_relative_since(n: int) -> None:
    assert parse_since(f"{n}d", NOW) == NOW - timedelta(days=n)
    assert parse_since(f" {n}h ", NOW) == NOW - timedelta(hours=n)


def test_absolute_since() -> None:
    assert parse_since("2026-12-20T00:00:00", NOW) == datetime(2026, 12, 20, tzinfo=UTC)
    absolute = parse_since("2026-12-20T00:00:00-08:00", NOW)
    assert absolute == datetime(2026, 12, 20, 8, tzinfo=UTC) and absolute.tzinfo is UTC
    assert parse_since("2026-12-20T00:00:00", NOW).tzinfo is UTC
    with pytest.raises(ValueError):
        parse_since("7w", NOW)
