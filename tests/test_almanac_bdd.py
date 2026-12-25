"""US-0022 scenarios: the computed almanac through the owner route and the read model."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from pytest_bdd import given, parsers, scenarios, then, when

from almanac.moon import next_phases
from core.settings import Settings
from ingestion.read_models import ReadModelInputs, render
from tests.identity_sandbox import signed_in_client

scenarios("almanac.feature")

ZONE = ZoneInfo("America/Los_Angeles")
#: NOAA Solar Calculator at 48.09 N, 122.58 W (local time, PDT in June, PST in December).
NOAA = {
    "2026-06-21": ("05:10", "21:14"),
    "2026-12-21": ("07:58", "16:19"),
}
#: Published (USNO) principal phases, UTC.
PUBLISHED = {
    "new": datetime(2024, 1, 11, 11, 57, tzinfo=UTC),
    "full": datetime(2024, 1, 25, 17, 54, tzinfo=UTC),
}


def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'almanac.db'}",
    )


@given("the town point", target_fixture="world")
def town(tmp_path: Path) -> dict[str, Any]:
    return {"settings": settings(tmp_path)}


@when("the almanac is requested for each day of December", target_fixture="lengths")
def december(world: dict[str, Any]) -> dict[int, int]:
    with signed_in_client(world["settings"]) as client:
        return {
            d: client.get("/api/v1/almanac", params={"date": f"2026-12-{d:02d}"}).json()["sun"][
                "day_length_s"
            ]
            for d in range(1, 32)
        }


@then("December 21 or 22 has the minimum day length")
def shortest(lengths: dict[int, int]) -> None:
    assert min(lengths, key=lambda d: lengths[d]) in (21, 22)
    assert lengths[1] > lengths[21] < lengths[31]


@given("2026-06-21 and 2026-12-21 at the town point", target_fixture="world")
def solstices(tmp_path: Path) -> dict[str, Any]:
    return {"settings": settings(tmp_path)}


@when("`GET /api/v1/almanac?date=` is called", target_fixture="docs")
def requested(world: dict[str, Any]) -> dict[str, dict[str, Any]]:
    with signed_in_client(world["settings"]) as client:
        assert client.get("/api/v1/almanac").status_code == 200
        return {d: client.get("/api/v1/almanac", params={"date": d}).json() for d in NOAA}


@then("sunrise and sunset are within 2 minutes of the NOAA Solar Calculator")
def noaa(docs: dict[str, dict[str, Any]]) -> None:
    for day, (rise, set_) in NOAA.items():
        sun = docs[day]["sun"]
        for key, expected in (("sunrise", rise), ("sunset", set_)):
            got = datetime.fromisoformat(sun[key]).astimezone(ZONE)
            want = datetime.combine(
                date.fromisoformat(day), datetime.strptime(expected, "%H:%M").time(), tzinfo=ZONE
            )
            assert abs(got - want) <= timedelta(minutes=2), (day, key, got)
        assert docs[day]["moon"]["name"] and 0 <= docs[day]["moon"]["illumination"] <= 1
        assert set(docs[day]["next_phases"]) == {"new", "first_quarter", "full", "last_quarter"}


@given("the published new and full moons of January 2024", target_fixture="published")
def published() -> dict[str, datetime]:
    return PUBLISHED


@when("the next phases are computed from a day before each", target_fixture="computed")
def computed(published: dict[str, datetime]) -> dict[str, datetime]:
    return {name: next_phases(at - timedelta(days=1))[name] for name, at in published.items()}


@then("each is within 6 hours of the published time")
def within(published: dict[str, datetime], computed: dict[str, datetime]) -> None:
    for name, at in published.items():
        assert abs(computed[name] - at) <= timedelta(hours=6), name
        # In practice the principal terms land within minutes.
        assert abs(computed[name] - at) <= timedelta(minutes=10), name


@given(parsers.parse("the read models are rendered on {day}"), target_fixture="almanac")
def rendered(day: str) -> dict[str, Any]:
    at = datetime.combine(date.fromisoformat(day), datetime.min.time(), tzinfo=ZONE).replace(hour=9)
    files = render(ReadModelInputs(history={}, vintage=None), at.astimezone(UTC), ZONE)
    return dict(json.loads(files["almanac.json"]))


@then("`almanac.json` has 8 days from 2026-12-25 with sun events and a moon phase")
def eight_days(almanac: dict[str, Any]) -> None:
    days = almanac["days"]
    assert [d["date"] for d in days] == [
        (date(2026, 12, 25) + timedelta(days=i)).isoformat() for i in range(8)
    ]
    assert almanac["location"]["label"] == "Greenbank, WA"
    for d in days:
        assert d["sun"]["civil_dawn"] < d["sun"]["sunrise"] < d["sun"]["sunset"]
        assert d["sun"]["golden_evening"]["end"] <= d["sun"]["civil_dusk"]
        assert d["moon"]["name"]
    # The day after the solstice lengthens.
    assert days[0]["sun"]["day_length_change_s"] > 0
