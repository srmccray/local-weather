"""The forecast the site shows: NWS with the chosen source's values (TASK-0119, ADR-0035). Pure.

For each NWS hour and each picked variable:
- the value is the chosen source's value for the same hour, minus the pick's bias;
- where the chosen source has no value for that hour, it is NWS's own value, counted in
  ``filled``.
Every other field is NWS's. So no published value is an unexplained mix: each is the
chosen value minus the stated bias, or the NWS value.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from forecasts.selection import FALLBACK, FIELDS, VARIABLES, Pick
from forecasts.vintages import ForecastHour, Vintage


@dataclass(frozen=True)
class Blended:
    vintage: Vintage
    #: Per picked variable, the hours that kept NWS's value because the chosen source had none.
    filled: Mapping[str, int]


def blend(
    nws: Vintage,
    chosen: Mapping[str, tuple[Pick, Vintage | None]],
    since: datetime | None = None,
) -> Blended:
    """``nws`` with each picked variable taken from its chosen vintage.

    A pick of ``FALLBACK``, or with no chosen vintage, leaves that variable as NWS's.
    ``filled`` counts only hours after ``since``: the ones still ahead.
    """
    active = {
        v: (pick, {h.valid_at: h for h in vintage.hours})
        for v, (pick, vintage) in chosen.items()
        if v in VARIABLES and vintage is not None and pick.key != FALLBACK
    }
    filled = dict.fromkeys(active, 0)
    hours = []
    for hour in nws.hours:
        changes: dict[str, Any] = {}
        for variable, (pick, by_hour) in active.items():
            field = FIELDS[variable]
            other = by_hour.get(hour.valid_at)
            value = getattr(other, field) if other is not None else None
            if value is None:
                if since is None or hour.valid_at > since:
                    filled[variable] += 1
                continue
            changes[field] = round(value - pick.bias_c, 2) if pick.bias_c else value
        hours.append(replace(hour, **changes) if changes else hour)
    return Blended(replace(nws, hours=tuple(hours)), filled)


def nws_values(hour: ForecastHour) -> dict[str, float | None]:
    """The NWS values kept beside the chosen ones: ``temperature_nws_c`` and
    ``precip_probability_nws_pct``."""
    return {
        "temperature_nws_c": hour.temperature_c,
        "precip_probability_nws_pct": hour.precip_probability_pct,
    }
