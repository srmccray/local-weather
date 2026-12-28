"""'Good day for…' windows (TASK-0084, ADR-0029 §5). Pure.

Each activity is data: named per-hour rules and a minimum length. A window is a maximal run of
consecutive forecast hours where every rule holds, at least the minimum long. Context the
forecast lacks (daylight, tides, small craft advisories, rain already observed) arrives as plain
values, because ``forecasts`` may not import ``almanac`` (ADR-0014).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from forecasts.vintages import ForecastHour

HOUR = timedelta(hours=1)
HALF = timedelta(minutes=30)
DRY_POP_PCT = 20.0
WET_MM = 0.25
RAIN_LOOKBACK = timedelta(hours=24)
PAINT_MIN_C, PAINT_MAX_C, PAINT_MAX_RH = 10.0, 32.0, 85.0
KAYAK_WIND_MS, KAYAK_GUST_MS = 4.5, 6.7
MAX_WINDOWS = 3


@dataclass(frozen=True)
class Span:
    start: datetime
    end: datetime

    def holds(self, t: datetime) -> bool:
        return self.start <= t < self.end


@dataclass(frozen=True)
class TideTurn:
    time: datetime
    high: bool


@dataclass(frozen=True)
class Context:
    daylight: tuple[Span, ...] = ()
    #: Small craft advisories (or stronger) for PZZ133/PZZ134.
    advisories: tuple[Span, ...] = ()
    tides: tuple[TideTurn, ...] = ()
    #: Hours, observed or forecast, with at least 0.25 mm.
    wet: tuple[datetime, ...] = ()


Check = Callable[[ForecastHour, Context], bool]


def dry(h: ForecastHour, _: Context) -> bool:
    if h.precip_probability_pct is None and h.precip_mm is None:
        return False
    return (h.precip_probability_pct or 0) < DRY_POP_PCT and (h.precip_mm or 0) == 0


def daylight(h: ForecastHour, ctx: Context) -> bool:
    mid = h.valid_at + HALF
    return any(s.holds(mid) for s in ctx.daylight)


def dry_day_before(h: ForecastHour, ctx: Context) -> bool:
    return not any(h.valid_at - RAIN_LOOKBACK <= t < h.valid_at for t in ctx.wet)


def mild(h: ForecastHour, _: Context) -> bool:
    return h.temperature_c is not None and PAINT_MIN_C <= h.temperature_c <= PAINT_MAX_C


def not_humid(h: ForecastHour, _: Context) -> bool:
    return h.humidity_pct is not None and h.humidity_pct < PAINT_MAX_RH


def light_wind(h: ForecastHour, _: Context) -> bool:
    if h.wind_speed_ms is None or h.wind_speed_ms > KAYAK_WIND_MS:
        return False
    gust = h.wind_gust_ms if h.wind_gust_ms is not None else h.wind_speed_ms
    return gust <= KAYAK_GUST_MS


def rising_tide(h: ForecastHour, ctx: Context) -> bool:
    """Between a low and the next high. Past the last known turn the tide is unknown."""
    mid = h.valid_at + HALF
    after = [t for t in ctx.tides if t.time > mid]
    if not after or not min(after, key=lambda t: t.time).high:
        return False
    before = [t for t in ctx.tides if t.time <= mid]
    return not before or not max(before, key=lambda t: t.time).high


def no_advisory(h: ForecastHour, ctx: Context) -> bool:
    return not any(s.start < h.valid_at + HOUR and h.valid_at < s.end for s in ctx.advisories)


@dataclass(frozen=True)
class Activity:
    name: str
    label: str
    rules: tuple[tuple[str, Check], ...]
    min_hours: int


RULES: tuple[Activity, ...] = (
    Activity(
        "mow",
        "Mowing",
        (("rain", dry), ("dark", daylight), ("wet ground", dry_day_before)),
        2,
    ),
    Activity(
        "paint",
        "Painting",
        (("rain", dry), ("dark", daylight), ("temperature", mild), ("humidity", not_humid)),
        4,
    ),
    Activity(
        "kayak",
        "Kayaking",
        (
            ("wind", light_wind),
            ("dark", daylight),
            ("falling tide", rising_tide),
            ("small craft advisory", no_advisory),
        ),
        2,
    ),
)


def failing(h: ForecastHour, ctx: Context, activity: Activity) -> str | None:
    """The first rule ``h`` breaks, or ``None`` when it keeps them all."""
    return next((name for name, check in activity.rules if not check(h, ctx)), None)


@dataclass(frozen=True)
class Window:
    start: datetime
    #: Exclusive: the end of the last good hour.
    end: datetime
    hours: int
    #: Why the next hour fails, or ``None`` when the forecast ends.
    ends_because: str | None


def windows(hours: Sequence[ForecastHour], ctx: Context, activity: Activity) -> list[Window]:
    """Maximal runs of consecutive good hours, at least ``min_hours`` long, oldest first."""
    ordered = sorted(hours, key=lambda h: h.valid_at)
    reasons = [failing(h, ctx, activity) for h in ordered]
    out: list[Window] = []
    run: list[ForecastHour] = []
    for i, h in enumerate(ordered):
        gap = bool(run) and h.valid_at != run[-1].valid_at + HOUR
        if reasons[i] is None and not gap:
            run.append(h)
            continue
        if run and len(run) >= activity.min_hours:
            out.append(Window(run[0].valid_at, run[-1].valid_at + HOUR, len(run),
                              "forecast gap" if gap else reasons[i]))  # fmt: skip
        run = [h] if reasons[i] is None else []
    if len(run) >= activity.min_hours:
        out.append(Window(run[0].valid_at, run[-1].valid_at + HOUR, len(run), None))
    return out


def blocker(hours: Sequence[ForecastHour], ctx: Context, activity: Activity) -> str | None:
    """The rule that fails the most hours: the plain reason no window fits."""
    counts = Counter(r for h in hours if (r := failing(h, ctx, activity)) is not None)
    return counts.most_common(1)[0][0] if counts else None


def with_forecast_rain(ctx: Context, hours: Sequence[ForecastHour]) -> Context:
    """``ctx`` with the forecast's own wet hours added to the observed ones."""
    wet = {*ctx.wet, *(h.valid_at for h in hours if (h.precip_mm or 0) >= WET_MM)}
    return Context(ctx.daylight, ctx.advisories, ctx.tides, tuple(sorted(wet)))


def planner_doc(hours: Sequence[ForecastHour], ctx: Context, now: datetime) -> dict[str, Any]:
    """The next windows per activity from ``now`` on, for ``planner.json``."""
    ahead = [h for h in hours if h.valid_at + HOUR > now]
    full = with_forecast_rain(ctx, hours)
    out = []
    for activity in RULES:
        found = windows(ahead, full, activity)[:MAX_WINDOWS]
        out.append(
            {
                "name": activity.name,
                "label": activity.label,
                "min_hours": activity.min_hours,
                "windows": [
                    {
                        "start": w.start.isoformat(),
                        "end": w.end.isoformat(),
                        "hours": w.hours,
                        "ends_because": w.ends_because,
                    }
                    for w in found
                ],  # fmt: skip
                "none_because": None if found else blocker(ahead, full, activity),
            }
        )
    horizon = max((h.valid_at + HOUR for h in ahead), default=None)
    return {"activities": out, "horizon": horizon.isoformat() if horizon else None}
