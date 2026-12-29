"""The blended forecast in the read models (TASK-0119, ADR-0035 §5, §6).

``hourly.json`` and ``daily.json`` show the blend, keep NWS's own values beside it so the
Forecast setting can switch back in the browser, and say what was chosen in ``selection``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from forecasts.blend import Blended, blend, nws_values
from forecasts.selection import FALLBACK, VARIABLES, Pick
from forecasts.selection_store import SelectionStore
from forecasts.store import ForecastStore
from forecasts.vintages import DailySummary, ForecastHour, Vintage

#: A chosen source whose newest vintage is older than this is not used until it is fresh.
STALE_AFTER = timedelta(hours=12)


@dataclass(frozen=True)
class ForecastInputs:
    #: The blend: NWS with the chosen values; ``None`` before any NWS forecast.
    vintage: Vintage | None
    #: NWS's own forecast, for the values kept beside the blend.
    nws: Vintage | None
    selection: Sequence[Mapping[str, Any]] = field(default_factory=tuple)


def selection_entries(
    picks: Mapping[str, Pick], blended: Blended | None, stale: set[str]
) -> list[dict[str, Any]]:
    """Each pick with ``filled_hours`` and ``stale``; a variable never picked is NWS."""
    out = []
    for variable in VARIABLES:
        pick = picks.get(variable) or Pick(variable, *FALLBACK, 0.0, "not chosen yet", True)
        filled = blended.filled.get(variable, 0) if blended else 0
        out.append({**vars(pick), "filled_hours": filled, "stale": variable in stale})
    return out


async def forecast_inputs(forecasts: ForecastStore, now: datetime) -> ForecastInputs:
    """The latest NWS forecast, blended with the stored picks."""
    nws = await forecasts.latest(*FALLBACK)
    picks = await SelectionStore(forecasts.engine).current()
    chosen: dict[str, tuple[Pick, Vintage | None]] = {}
    stale: set[str] = set()
    for variable, pick in picks.items():
        if pick.key == FALLBACK:
            continue
        vintage = await forecasts.latest(*pick.key)
        if vintage is None or now - vintage.issued_at > STALE_AFTER:
            stale.add(variable)
            vintage = None
        chosen[variable] = (pick, vintage)
    # The same start as ``upcoming``: the current hour's slot has not ended.
    blended = blend(nws, chosen, now - timedelta(hours=1)) if nws is not None else None
    return ForecastInputs(
        blended.vintage if blended else None, nws, selection_entries(picks, blended, stale)
    )


def hours_with_nws(
    docs: Sequence[dict[str, Any]], nws: Sequence[ForecastHour]
) -> list[dict[str, Any]]:
    """Each hour doc with NWS's own temperature and rain chance for the same hour."""
    by_hour = {h.valid_at: h for h in nws}
    blank = {"temperature_nws_c": None, "precip_probability_nws_pct": None}
    return [
        {**d, **(nws_values(by_hour[d["valid_at"]]) if d["valid_at"] in by_hour else blank)}
        for d in docs
    ]


def days_with_nws(
    docs: Sequence[dict[str, Any]], nws: Sequence[DailySummary]
) -> list[dict[str, Any]]:
    """Each day doc with NWS's own high, low and highest rain chance for the same day."""
    by_day = {d.day: d for d in nws}
    out = []
    for d in docs:
        own = by_day.get(d["day"])
        out.append(
            {
                **d,
                "temperature_min_nws_c": own.temperature_min_c if own else None,
                "temperature_max_nws_c": own.temperature_max_c if own else None,
                "precip_probability_max_nws_pct": own.precip_probability_max_pct if own else None,
            }
        )
    return out
