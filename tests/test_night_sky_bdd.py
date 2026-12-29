"""US-0124 scenarios: tonight's window and the aurora watch in almanac.json (TASK-0124)."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from pytest_bdd import given, parsers, scenarios, then, when

from almanac.kp_store import Kp, KpStore
from forecasts.vintages import ForecastHour, Vintage
from ingestion.publish import publish_read_models, sink_from_url
from ingestion.read_models import ReadModelInputs, render
from observations.store import ObservationStore

scenarios("night_sky.feature")

ZONE = ZoneInfo("America/Los_Angeles")
#: 17:00 local on 2027-01-07, the day of the new moon; astronomical dusk is at 18:26.
NOW = datetime(2027, 1, 8, 1, 0, tzinfo=UTC)
#: Noon local on the June solstice: the night has barely 75 minutes of darkness.
JUNE = datetime(2027, 6, 21, 19, 0, tzinfo=UTC)


def local(hour: int, at: datetime = NOW) -> datetime:
    """``hour`` local tonight (00:00 to 06:00 meaning after midnight) in UTC."""
    day = at.astimezone(ZONE).date() + timedelta(days=1 if hour < 12 else 0)
    return datetime(day.year, day.month, day.day, hour, tzinfo=ZONE).astimezone(UTC)


def inputs(
    at: datetime, sky: Any, kp: list[tuple[datetime, float]] | None = None
) -> ReadModelInputs:
    hours = tuple(
        ForecastHour(
            at + timedelta(hours=i), temperature_c=2.0, sky_cover_pct=sky(at + timedelta(hours=i))
        )
        for i in range(30)
    )
    vintage = Vintage("open-meteo", "best_match", at - timedelta(hours=1), at, hours)
    return ReadModelInputs(history={}, vintage=vintage, kp=kp or [])


def tonight(world: dict[str, Any], key: str = "inputs") -> dict[str, Any]:
    doc = json.loads(render(world[key], world["at"], ZONE)["almanac.json"])
    return dict(doc["tonight"])


def clear_between(start: datetime, end: datetime, otherwise: float = 80.0) -> Any:
    return lambda t: 10.0 if start <= t < end else otherwise


@given("10 % cloud from 23:00 to 03:00 and a new moon", target_fixture="world")
def clear_spell() -> dict[str, Any]:
    window = clear_between(local(23), local(3))
    return {
        "at": NOW,
        "inputs": inputs(NOW, window),
        "cloudy": inputs(NOW, lambda t: 80.0),
    }


@given(parsers.parse("a Kp forecast of {kp:f} from 22:00 tonight"), target_fixture="world")
def strong_kp(kp: float) -> dict[str, Any]:
    periods = [(local(19), 3.0), (local(22), kp), (local(1), 5.33)]
    quiet = [(local(19), 3.0), (local(22), 4.0), (local(1), 3.67)]
    return {
        "at": NOW,
        "inputs": inputs(NOW, lambda t: 90.0, periods),
        "quiet": inputs(NOW, lambda t: 90.0, quiet),
    }


@given("a clear night at the June solstice", target_fixture="world")
def june() -> dict[str, Any]:
    return {"at": JUNE, "inputs": inputs(JUNE, lambda t: 0.0)}


@given("a stored Kp of 8 from 22:00 tonight", target_fixture="world")
def stored_kp(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return {"at": NOW, "database_url": database_url, "site": tmp_path / "site"}


@when("tonight is worked out", target_fixture="sky")
def work_out(world: dict[str, Any]) -> dict[str, Any]:
    return tonight(world)


@when("the read models are published from the database", target_fixture="sky")
def publish_from_db(world: dict[str, Any]) -> dict[str, Any]:
    async def go() -> None:
        db = ObservationStore.from_url(world["database_url"], clock=lambda: NOW)
        try:
            periods = [
                Kp(local(22), 8.0, "predicted", "G4"),
                Kp(local(22) - timedelta(days=3), 9.0, "observed"),
            ]
            await KpStore(db.engine).record(periods, NOW)
            await publish_read_models(db, sink_from_url(f"file://{world['site']}"), (), NOW, ZONE)
        finally:
            await db.dispose()

    asyncio.run(go())
    return dict(json.loads((world["site"] / "almanac.json").read_text())["tonight"])


@then("the stargazing window is 23:00 to 03:00")
def check_window(sky: dict[str, Any]) -> None:
    window = sky["stargazing"]
    assert (window["start"], window["end"]) == (local(23).isoformat(), local(3).isoformat())
    assert window["moon_note"] == {"kind": "down", "at": None}


@then("with 80 % cloud there is none")
def check_cloudy(world: dict[str, Any]) -> None:
    assert tonight(world, "cloudy")["stargazing"] is None


@then(parsers.parse("aurora is possible from 22:00 with Kp {kp:f}, not high in the sky"))
def check_aurora(sky: dict[str, Any], kp: float) -> None:
    assert sky["aurora"] == {
        "kp_max": kp,
        "from": local(22).isoformat(),
        "to": local(1).isoformat(),
        "high": False,
    }
    assert sky["stargazing"] is None  # 90 % cloud


@then("with Kp 4 there is no aurora watch")
def check_quiet(world: dict[str, Any]) -> None:
    assert tonight(world, "quiet")["aurora"] is None


@then("there is no stargazing window")
def check_june(sky: dict[str, Any]) -> None:
    assert sky == {"aurora": None, "stargazing": None}


@then("almanac.json says aurora is possible and may be high in the sky")
def check_stored(sky: dict[str, Any]) -> None:
    assert sky["aurora"] is not None
    assert (sky["aurora"]["kp_max"], sky["aurora"]["high"]) == (8.0, True)
