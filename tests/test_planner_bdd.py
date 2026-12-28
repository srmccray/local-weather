"""US-0084 scenarios: "good day for" windows through the read-model publish (TASK-0084)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from pytest_bdd import given, scenarios, then, when

from almanac.tides import TideEvent, TideSnapshot
from forecasts.alerts import AlertRecord
from forecasts.open_meteo import split_models
from forecasts.planner import RULES, failing
from forecasts.vintages import ForecastHour, Vintage
from ingestion.planner_context import planner_context
from ingestion.read_models import ReadModelInputs, render
from observations.aggregate import (
    ObservationKey,
    ObservationRecord,
    ObservationValues,
    StoredObservation,
)

scenarios("planner.feature")

ZONE = ZoneInfo("America/Los_Angeles")
NOW = datetime(2026, 6, 15, 15, tzinfo=UTC)  # 08:00 PDT
FIXTURE = Path(__file__).parents[1] / "src/providers/fixtures/open_meteo/forecast.json"


def local(day: int, hour: int) -> datetime:
    return datetime(2026, 6, 15 + day, hour, tzinfo=ZONE).astimezone(UTC)


def hours(**over: Any) -> tuple[ForecastHour, ...]:
    out = []
    for i in range(48):
        t = NOW + timedelta(hours=i)
        values = {
            "temperature_c": 18.0,
            "humidity_pct": 60.0,
            "precip_probability_pct": 5.0,
            "precip_mm": 0.0,
            "wind_speed_ms": 2.0,
            "wind_gust_ms": 3.0,
        }
        for name, rule in over.items():
            values[name] = rule(t, values[name])
        out.append(ForecastHour(t, **values))
    return tuple(out)


def vintage(hs: tuple[ForecastHour, ...]) -> Vintage:
    return Vintage("open-meteo", "best_match", NOW - timedelta(hours=1), NOW, hs)


def obs(at: datetime, rain_mm: float) -> StoredObservation:
    key = ObservationKey("nws:KPAE", "KPAE", at)
    values = ObservationValues(temperature_c=14.0, precip_last_hour_mm=rain_mm)
    return StoredObservation(ObservationRecord(key, values, at), 1)


def advisory(start: datetime, end: datetime) -> AlertRecord:
    return AlertRecord(
        id="sca",
        event="Small Craft Advisory",
        status="Actual",
        message_type="Alert",
        severity="Minor",
        urgency="Expected",
        certainty="Likely",
        headline=None,
        description=None,
        instruction=None,
        area="Admiralty Inlet",
        zones=("PZZ134",),
        references=(),
        sent=NOW - timedelta(hours=2),
        effective=NOW - timedelta(hours=2),
        onset=start,
        expires=end,
        ends=end,
    )


def tides(*events: tuple[datetime, str]) -> TideSnapshot:
    extremes = tuple(TideEvent(t, 2.5 if k == "high" else 0.3, k) for t, k in events)
    return TideSnapshot("9447905", extremes, "9444900", None, ())


def activity(doc: dict[str, Any], name: str) -> dict[str, Any]:
    return next(a for a in doc["activities"] if a["name"] == name)


def at(text: str) -> datetime:
    return datetime.fromisoformat(text)


@given("rain observed at 06:00 this morning and a dry forecast", target_fixture="inputs")
def rained() -> ReadModelInputs:
    history = [obs(local(0, 6), 1.2), obs(local(0, 7), 0.0), obs(NOW, 0.0)]
    return ReadModelInputs(history={"KPAE": history}, vintage=vintage(hours()))


@given("a mild forecast with 90% humidity from noon until 17:00", target_fixture="inputs")
def humid() -> ReadModelInputs:
    def rh(t: datetime, v: float) -> float:
        return 90.0 if local(0, 12) <= t < local(0, 17) else v

    return ReadModelInputs(history={}, vintage=vintage(hours(humidity_pct=rh)))


@given(
    "light wind, a low tide at 09:00 and a high at 15:00, and a small craft advisory tomorrow",
    target_fixture="inputs",
)
def paddle() -> ReadModelInputs:
    snap = tides((local(0, 9), "low"), (local(0, 15), "high"), (local(0, 21), "low"))
    return ReadModelInputs(
        history={},
        vintage=vintage(hours()),
        tides=snap,
        alerts=(advisory(local(1, 0), local(2, 0)),),
    )


@given("hourly forecasts, tides, daylight and marine advisories", target_fixture="inputs")
def recorded() -> ReadModelInputs:
    now = datetime(2026, 12, 25, 5, tzinfo=UTC)
    payload = json.loads(FIXTURE.read_text())
    best = next(v for v in split_models(payload, ("best_match",), now, now))
    snap = tides(*((now + timedelta(hours=6 * k + 2), ("low", "high")[k % 2]) for k in range(28)))
    sca = advisory(now + timedelta(hours=40), now + timedelta(hours=70))
    return ReadModelInputs(history={}, vintage=best, tides=snap, alerts=(sca,))


@when("the read models are published", target_fixture="doc")
def publish(inputs: ReadModelInputs) -> dict[str, Any]:
    return json.loads(render(inputs, NOW, ZONE)["planner.json"])


@when("the planner finds windows for each activity", target_fixture="doc")
def publish_recorded(inputs: ReadModelInputs) -> dict[str, Any]:
    assert inputs.vintage is not None
    now = inputs.vintage.issued_at
    doc = json.loads(render(inputs, now, ZONE)["planner.json"])
    doc["_inputs"], doc["_now"] = inputs, now
    return doc


@then("the first mowing window starts no sooner than 24 hours after the rain")
def mow_waits(doc: dict[str, Any]) -> None:
    first = activity(doc, "mow")["windows"][0]
    assert at(first["start"]) == local(1, 7)
    assert at(first["start"]) - local(0, 6) > timedelta(hours=24)
    assert first["ends_because"] == "dark"


@then("today's mowing hours are held back by wet ground")
def mow_today(doc: dict[str, Any]) -> None:
    assert all(at(w["start"]) >= local(1, 0) for w in activity(doc, "mow")["windows"])


@then("painting runs from 08:00 until noon, ended by humidity, and again from 17:00 to dusk")
def paint(doc: dict[str, Any]) -> None:
    windows = activity(doc, "paint")["windows"]
    assert (at(windows[0]["start"]), at(windows[0]["end"])) == (local(0, 8), local(0, 12))
    assert windows[0]["ends_because"] == "humidity" and windows[0]["hours"] == 4
    assert (at(windows[1]["start"]), at(windows[1]["end"])) == (local(0, 17), local(0, 21))
    assert windows[1]["ends_because"] == "dark"


@then("the only kayaking window is 09:00 to 15:00 today, ended by the falling tide")
def kayak(doc: dict[str, Any]) -> None:
    kayaking = activity(doc, "kayak")
    assert [(at(w["start"]), at(w["end"])) for w in kayaking["windows"]] == [
        (local(0, 9), local(0, 15))
    ]
    assert kayaking["windows"][0]["ends_because"] == "falling tide"


@then("every hour inside every window satisfies every rule of its activity")
def every_rule(doc: dict[str, Any]) -> None:
    inputs, now = doc["_inputs"], doc["_now"]
    hs = {h.valid_at: h for h in inputs.vintage.hours}
    ctx = planner_context(list(hs.values()), (), inputs.tides, inputs.alerts, now, ZONE)
    found = 0
    for rules in RULES:
        for w in activity(doc, rules.name)["windows"]:
            t = at(w["start"])
            while t < at(w["end"]):
                assert failing(hs[t], ctx, rules) is None, (rules.name, t)
                t += timedelta(hours=1)
                found += 1
    assert found > 0


@then("no window is shorter than its activity's minimum")
def minimum(doc: dict[str, Any]) -> None:
    for rules in RULES:
        for w in activity(doc, rules.name)["windows"]:
            assert w["hours"] >= rules.min_hours
            assert at(w["end"]) - at(w["start"]) == timedelta(hours=w["hours"])
