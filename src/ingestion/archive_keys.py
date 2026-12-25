"""Raw-archive object keys (ADR-0023): ``raw/<provider>/<yyyy>/<mm>/<dd>/<fetched_at>.json.gz``.

Keys use zero-padded UTC with microseconds, so for one provider they sort
chronologically and are unique per instant.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

ROOT = "raw"
SUFFIX = ".json.gz"
STAMP = "%Y%m%dT%H%M%S.%fZ"
PROVIDER = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")
DURATION = re.compile(r"^(\d+)([dh])$")


def validate_provider(provider: str) -> str:
    if not PROVIDER.fullmatch(provider):
        raise ValueError(f"invalid provider name: {provider!r}")
    return provider


def as_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        raise ValueError("archive timestamps must be timezone-aware")
    return moment.astimezone(UTC)


def day_prefix(provider: str, day: datetime) -> str:
    utc = as_utc(day)
    return f"{ROOT}/{validate_provider(provider)}/{utc:%Y/%m/%d}/"


def archive_key(provider: str, fetched_at: datetime) -> str:
    utc = as_utc(fetched_at)
    return f"{day_prefix(provider, utc)}{utc.strftime(STAMP)}{SUFFIX}"


def parse_key(key: str) -> tuple[str, datetime]:
    """Inverse of :func:`archive_key`."""
    parts = key.split("/")
    if len(parts) != 6 or parts[0] != ROOT or not parts[5].endswith(SUFFIX):
        raise ValueError(f"not an archive key: {key!r}")
    stamp = datetime.strptime(parts[5].removesuffix(SUFFIX), STAMP).replace(tzinfo=UTC)
    if archive_key(parts[1], stamp) != key:
        raise ValueError(f"not a canonical archive key: {key!r}")
    return parts[1], stamp


def day_prefixes(provider: str, since: datetime, until: datetime) -> list[str]:
    """Every day prefix from ``since`` to ``until`` inclusive, oldest first."""
    day, last = as_utc(since).date(), as_utc(until).date()
    prefixes = []
    while day <= last:
        prefixes.append(day_prefix(provider, datetime(day.year, day.month, day.day, tzinfo=UTC)))
        day += timedelta(days=1)
    return prefixes


def parse_since(text: str, now: datetime) -> datetime:
    """``7d`` / ``36h`` relative to ``now``, or an ISO-8601 instant (naive means UTC)."""
    if match := DURATION.fullmatch(text.strip()):
        amount, unit = int(match[1]), match[2]
        return as_utc(now) - (timedelta(days=amount) if unit == "d" else timedelta(hours=amount))
    parsed = datetime.fromisoformat(text.strip())
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)
