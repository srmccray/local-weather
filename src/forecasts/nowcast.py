"""The 2-hour rain nowcast (TASK-0087, ADR-0030). Pure.

Open-Meteo ``minutely_15`` values cover the 15 minutes *before* their time label, so the value
labelled 15:30 is the rain from 15:15 to 15:30. Snowfall comes in centimetres; 7 cm of snow is
10 mm of water.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

MODELS = ("ncep_rrfs_conus", "gfs_hrrr")
SLOT = timedelta(minutes=15)
SLOTS = 8
WET_MM = 0.1
LIGHT_MMH = 2.5
MODERATE_MMH = 7.6
SNOW_WATER = 10 / 7
AGREE_SLOTS = 7
#: Land zones whose precipitation alerts a dry nowcast defers to (ADR-0030 §5).
LAND_ZONES = frozenset({"WAZ333", "WAC029"})
WET_EVENTS = ("Flood", "Winter Storm", "Winter Weather", "Snow", "Ice", "Freezing", "Blizzard")


@dataclass(frozen=True)
class Slot:
    start: datetime
    #: Model -> precipitation (mm) in the slot, for the models that report it.
    rain: Mapping[str, float] = field(default_factory=dict)
    #: Model -> snowfall (cm) in the slot.
    snow_cm: Mapping[str, float] = field(default_factory=dict)

    @property
    def end(self) -> datetime:
        return self.start + SLOT

    def consensus(self) -> float | None:
        values = list(self.rain.values())
        return sum(values) / len(values) if values else None

    def wet(self, model: str | None = None) -> bool:
        amount = self.consensus() if model is None else self.rain.get(model)
        return amount is not None and amount >= WET_MM


def _parse(label: str) -> datetime:
    moment = datetime.fromisoformat(label)
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    return float(value)


def _at(column: Sequence[Any] | None, i: int) -> float | None:
    return _number(column[i]) if column is not None and i < len(column) else None


def slots(payload: Mapping[str, Any], now: datetime) -> tuple[Slot, ...]:
    """Up to 8 slots from the one holding ``now``, with each model's values."""
    block = payload.get("minutely_15") or {}
    out = []
    for i, label in enumerate(block.get("time", ())):
        start = _parse(label) - SLOT
        if start + SLOT <= now:
            continue
        rain, snow = {}, {}
        for model in MODELS:
            amount = _at(block.get(f"precipitation_{model}"), i)
            if amount is not None:
                rain[model] = amount
                snow[model] = _at(block.get(f"snowfall_{model}"), i) or 0.0
        out.append(Slot(start, rain, snow))
        if len(out) == SLOTS:
            break
    return tuple(out)


def runs(flags: Sequence[bool]) -> list[tuple[int, int]]:
    """Inclusive index ranges of consecutive true flags."""
    out: list[tuple[int, int]] = []
    for i, flag in enumerate(flags):
        if not flag:
            continue
        if out and out[-1][1] == i - 1:
            out[-1] = (out[-1][0], i)
        else:
            out.append((i, i))
    return out


def intensity(rate_mmh: float) -> str:
    if rate_mmh < LIGHT_MMH:
        return "light"
    return "moderate" if rate_mmh < MODERATE_MMH else "heavy"


def deferring_alert(alerts: Sequence[tuple[str, Sequence[str]]]) -> str | None:
    """The first active land-zone precipitation alert's event, as ``(event, zones)`` pairs."""
    return next(
        (
            event
            for event, zones in alerts
            if set(zones) & LAND_ZONES and any(word in event for word in WET_EVENTS)
        ),
        None,
    )


@dataclass(frozen=True)
class Nowcast:
    kind: str  # "dry", "showers" or "rain"
    confidence: str  # "high" or "low"
    models: tuple[str, ...]
    slots: tuple[Slot, ...]
    start: datetime | None = None
    #: The end of the rain, or ``None`` when it runs past the horizon.
    end: datetime | None = None
    intensity: str | None = None
    snow: bool = False
    #: The land-zone alert a dry nowcast defers to.
    alert: str | None = None


def confidence(cast: Sequence[Slot], models: Sequence[str]) -> str:
    if len(models) < 2:
        return "low"
    a, b = models[0], models[1]
    agree = sum(s.wet(a) == s.wet(b) for s in cast)
    firsts = [next((i for i, s in enumerate(cast) if s.wet(m)), None) for m in (a, b)]
    if firsts[0] is None or firsts[1] is None:
        close = firsts[0] is None and firsts[1] is None
    else:
        close = abs(firsts[0] - firsts[1]) <= 1
    return "high" if agree >= min(AGREE_SLOTS, len(cast)) and close else "low"


def nowcast(
    cast: Sequence[Slot], alerts: Sequence[tuple[str, Sequence[str]]] = ()
) -> Nowcast | None:
    """The next 2 hours, or ``None`` when no model reports any slot."""
    models = tuple(m for m in MODELS if any(m in s.rain for s in cast))
    if not models:
        return None
    cast = tuple(cast)
    level = confidence(cast, models)
    if not any(s.wet(m) for s in cast for m in models):
        return Nowcast("dry", level, models, cast, alert=deferring_alert(alerts))
    found = runs([s.wet() for s in cast])
    if len(found) != 1 or level == "low":
        return Nowcast("showers", level, models, cast)
    i, j = found[0]
    run = cast[i : j + 1]
    peak = max(s.consensus() or 0.0 for s in run) * 4
    water = sum(s.consensus() or 0.0 for s in run)
    snow = sum(sum(s.snow_cm.values()) / len(s.snow_cm) for s in run if s.snow_cm) * SNOW_WATER
    return Nowcast(
        "rain",
        level,
        models,
        cast,
        start=run[0].start,
        end=run[-1].end if j < len(cast) - 1 else None,
        intensity=intensity(peak),
        snow=snow > water / 2,
    )


def _iso(t: datetime | None) -> str | None:
    return t.isoformat() if t else None


def nowcast_doc(n: Nowcast) -> dict[str, Any]:
    """The ``nowcast.json`` body."""
    return {
        "kind": n.kind,
        "start": _iso(n.start),
        "end": _iso(n.end),
        "intensity": n.intensity,
        "precip": ("snow" if n.snow else "rain") if n.kind == "rain" else None,
        "confidence": n.confidence,
        "models": list(n.models),
        "alert": n.alert,
        "horizon": _iso(n.slots[-1].end if n.slots else None),
        "slots": [
            {
                "start": s.start.isoformat(),
                "rate_mmh": None if (c := s.consensus()) is None else round(c * 4, 2),
            }
            for s in n.slots
        ],
    }
