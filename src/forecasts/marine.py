"""Marine conditions beside Greenbank (TASK-0024): NWS zone text and model waves. Pure.

PZZ133 (Northern Inland Waters) covers Saratoga Passage and Holmes Harbor to the east;
PZZ134 is Admiralty Inlet to the west. ``wind`` and ``waves`` read the first clause of
each kind from the NWS wording and keep its knots and feet, with SI alongside.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from core.location import GREENBANK_NWS

ZONE_NAMES = {
    GREENBANK_NWS.marine_zone: "Northern Inland Waters (Saratoga Passage)",
    GREENBANK_NWS.admiralty_zone: "Admiralty Inlet",
}
ZONES = tuple(ZONE_NAMES)
KT_TO_MS = 0.514444
FT_TO_M = 0.3048

DIRECTION = r"(N|NNE|NE|ENE|E|ESE|SE|SSE|S|SSW|SW|WSW|W|WNW|NW|NNW|Variable|variable)"
WIND = re.compile(
    rf"\b{DIRECTION}\s+wind\s+(\d+)(?:\s+to\s+(\d+))?\s+kt(\s+or\s+less)?([^.]*)", re.I
)
LIGHT = re.compile(r"\blight\s+wind\b", re.I)
GUST = re.compile(r"gusts\s+(?:up\s+)?to\s+(\d+)\s+kt", re.I)
WAVES = re.compile(
    r"\b(?:waves|seas|wind\s+waves)\s+(?:around\s+)?(\d+)(?:\s+to\s+(\d+))?\s+ft(\s+or\s+less)?",
    re.I,
)


@dataclass(frozen=True)
class Wind:
    direction: str | None  # an 8/16-point name, "variable", or None for "light"
    min_kt: int
    max_kt: int
    gust_kt: int | None

    def doc(self) -> dict[str, Any]:
        def ms(kt: int | None) -> float | None:
            return None if kt is None else round(kt * KT_TO_MS, 2)

        return {
            "direction": self.direction,
            "min_kt": self.min_kt,
            "max_kt": self.max_kt,
            "gust_kt": self.gust_kt,
            "min_ms": ms(self.min_kt),
            "max_ms": ms(self.max_kt),
            "gust_ms": ms(self.gust_kt),
        }


@dataclass(frozen=True)
class Waves:
    min_ft: int
    max_ft: int

    def doc(self) -> dict[str, Any]:
        return {
            "min_ft": self.min_ft,
            "max_ft": self.max_ft,
            "min_m": round(self.min_ft * FT_TO_M, 2),
            "max_m": round(self.max_ft * FT_TO_M, 2),
        }


def wind(text: str) -> Wind | None:
    """The first wind clause: "SE wind 10 to 15 kt", "W wind 5 kt or less", gusts too."""
    m = WIND.search(text)
    if m:
        low, high = int(m.group(2)), int(m.group(3) or m.group(2))
        if m.group(4):  # "5 kt or less"
            low = 0
        gust = GUST.search(m.group(5) or "")
        direction = m.group(1)
        return Wind(
            "variable" if direction.lower() == "variable" else direction.upper(),
            min(low, high),
            max(low, high),
            int(gust.group(1)) if gust else None,
        )
    if LIGHT.search(text):
        return Wind(None, 0, 5, None)
    return None


def waves(text: str) -> Waves | None:
    """The first wave clause: "Waves around 2 ft or less", "Waves 3 to 4 ft", "Seas 3 ft"."""
    m = WAVES.search(text)
    if not m:
        return None
    low, high = int(m.group(1)), int(m.group(2) or m.group(1))
    if m.group(3):
        low = 0
    return Waves(min(low, high), max(low, high))


@dataclass(frozen=True)
class MarinePeriod:
    zone: str
    number: int
    name: str
    text: str
    issued_at: datetime | None


def _aware(text: str | None) -> datetime | None:
    if not text:
        return None
    moment = datetime.fromisoformat(text)
    return (moment if moment.tzinfo else moment.replace(tzinfo=UTC)).astimezone(UTC)


def parse_zone(zone: str, payload: Mapping[str, Any]) -> list[MarinePeriod]:
    """Every period of a zone forecast (GeoJSON ``properties`` or JSON-LD), in order."""
    body = payload.get("properties", payload)
    issued = _aware(body.get("updated"))
    periods = [
        MarinePeriod(zone, int(p["number"]), str(p["name"]), str(p["detailedForecast"]), issued)
        for p in body["periods"]
    ]
    return sorted(periods, key=lambda p: p.number)


def period_doc(p: MarinePeriod) -> dict[str, Any]:
    w, v = wind(p.text), waves(p.text)
    return {
        "number": p.number,
        "name": p.name,
        "text": p.text,
        "wind": w.doc() if w else None,
        "waves": v.doc() if v else None,
    }


@dataclass(frozen=True)
class MarineHour:
    time: datetime
    wave_height_m: float | None
    wave_period_s: float | None
    wave_dir_deg: float | None
    sst_c: float | None


def parse_open_meteo(payload: Mapping[str, Any]) -> list[MarineHour]:
    """Open-Meteo Marine hours (GMT), skipping hours with no value at all."""
    hourly = payload["hourly"]
    columns = ("wave_height", "wave_period", "wave_direction", "sea_surface_temperature")
    series = [hourly.get(c) or [None] * len(hourly["time"]) for c in columns]
    hours = []
    for i, stamp in enumerate(hourly["time"]):
        values = [s[i] if i < len(s) else None for s in series]
        if all(v is None for v in values):
            continue
        floats = [None if v is None else float(v) for v in values]
        moment = datetime.fromisoformat(stamp).replace(tzinfo=UTC)
        hours.append(MarineHour(moment, *floats))
    return hours


def marine_doc(
    zones: Mapping[str, Sequence[MarinePeriod]],
    hours: Sequence[MarineHour],
    alerts: Sequence[Mapping[str, Any]],
    now: datetime,
    count: int = 24,
) -> dict[str, Any]:
    """The ``GET /api/v1/marine`` and ``marine.json`` shape. ``alerts`` are alert docs."""
    upcoming = [h for h in hours if h.time >= now.replace(minute=0, second=0, microsecond=0)]
    return {
        "zones": [
            {
                "zone": zone,
                "name": ZONE_NAMES.get(zone, zone),
                "issued_at": periods[0].issued_at if periods else None,
                "periods": [period_doc(p) for p in periods],
            }
            for zone, periods in ((z, zones.get(z, ())) for z in ZONES)
        ],
        "hours": [
            {
                "time": h.time,
                "wave_height_m": h.wave_height_m,
                "wave_period_s": h.wave_period_s,
                "wave_dir_deg": h.wave_dir_deg,
                "sst_c": h.sst_c,
                "kind": "model",
            }
            for h in upcoming[:count]
        ],
        "alerts": [a for a in alerts if set(a.get("zones", ())) & set(ZONES)],
    }
