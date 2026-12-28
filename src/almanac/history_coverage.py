"""Which history days are hollow, and which should have filled by now (TASK-0051). Pure.

ERA5 runs about 5 days behind, and its daily top-up closes that gap. A day with no
usable temperature (TASK-0050) inside the lag is pending; one at least ``ERA5_LAG``
days old is overdue, which means the top-up has stopped.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from typing import Any

from almanac.history import DailyRecord
from almanac.history_days import ERA5, PARTIAL

#: Days after which ERA5 should have covered a day.
ERA5_LAG = 7


def era5_through(records: Iterable[DailyRecord]) -> date | None:
    """The newest day ERA5 has a temperature for."""
    return max((r.day for r in records if r.source == ERA5 and r.tmax_c is not None), default=None)


def coverage(
    days: Sequence[Mapping[str, Any]],
    today: date,
    newest_era5: date | None,
    lag: int = ERA5_LAG,
) -> dict[str, Any]:
    """``missing`` past days with no usable temperature, the ``overdue`` subset at least
    ``lag`` days old, and ``era5_through``. Today is still filling, so it is never missing."""
    missing = []
    for day in days:
        label = day["sources"]["temperature"]
        if day["date"] < today and (label is None or label["kind"] == PARTIAL):
            missing.append(day["date"])
    return {
        "missing": missing,
        "overdue": [d for d in missing if (today - d).days >= lag],
        "era5_through": newest_era5,
    }
