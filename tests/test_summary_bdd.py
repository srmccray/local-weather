"""US-0064 scenarios: the now.json summary, through ingestion.read_models.render."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from pytest_bdd import given, parsers, scenarios, then, when

from almanac.tides import TideEvent, TideSnapshot
from forecasts.alerts import AlertRecord
from forecasts.vintages import ForecastHour, Vintage
from ingestion.read_models import ReadModelInputs, render

scenarios("summary.feature")

# A non-Pacific zone: the domain must not depend on the site's zone (times are UTC).
ZONE = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 12, 25, 18, 0, tzinfo=UTC)


def hours(**at: dict[str, float]) -> tuple[ForecastHour, ...]:
    """24 calm, dry, mild hours from NOW, with overrides keyed by UTC hour 'hHH'."""
    out = []
    for i in range(30):
        t = NOW + timedelta(hours=i)
        values: dict[str, float] = {
            "temperature_c": 7.0,
            "precip_probability_pct": 5.0,
            "precip_mm": 0.0,
            "wind_gust_ms": 5.0,
        }
        values.update(at.get(f"h{t:%d%H}", {}))
        out.append(ForecastHour(t, **values))
    return tuple(out)


def vintage(hs: tuple[ForecastHour, ...]) -> Vintage:
    return Vintage("open-meteo", "best_match", NOW - timedelta(hours=1), NOW, hs)


def alert(event: str) -> AlertRecord:
    return AlertRecord(
        id="a1",
        event=event,
        status="Actual",
        message_type="Alert",
        severity="Severe",
        urgency="Expected",
        certainty="Likely",
        headline=None,
        description=None,
        instruction=None,
        area="Admiralty Inlet",
        zones=("PZZ134",),
        references=(),
        sent=NOW - timedelta(hours=2),
        effective=None,
        onset=None,
        expires=NOW + timedelta(hours=12),
        ends=NOW + timedelta(hours=20),
    )


@given(
    "hourly fixtures with rain starting at 23:00 and gusts to 30 mph at 08:00",
    target_fixture="inputs",
)
def rain_then_gusts() -> ReadModelInputs:
    wet = {"precip_probability_pct": 70.0, "precip_mm": 0.8}
    hs = hours(h2523=wet, h2600=wet, h2601=wet, h2608={"wind_gust_ms": 13.4})
    return ReadModelInputs(history={}, vintage=vintage(hs))


@given("an active Gale Warning and rain this evening", target_fixture="inputs")
def warning_and_rain() -> ReadModelInputs:
    hs = hours(h2520={"precip_probability_pct": 80.0, "precip_mm": 1.5})
    return ReadModelInputs(history={}, vintage=vintage(hs), alerts=(alert("Gale Warning"),))


@given("hourly fixtures that stay dry and calm with a king tide at 19:48", target_fixture="inputs")
def dry_with_king() -> ReadModelInputs:
    king = TideEvent(NOW + timedelta(hours=1, minutes=48), 3.4, "high")
    low = TideEvent(NOW + timedelta(hours=8), 0.2, "low")
    snap = TideSnapshot("9447905", (king, low), "9444900", None, (), king_threshold_m=3.3)
    return ReadModelInputs(history={}, vintage=vintage(hours()), tides=snap)


@when("the read models publish", target_fixture="summary")
def publish(inputs: ReadModelInputs) -> dict[str, Any]:
    files = render(inputs, NOW, ZONE)
    summary: dict[str, Any] = json.loads(files["now.json"])["summary"]
    assert summary["generated_from"]["model"] == "best_match"
    return summary


def kinds(summary: dict[str, Any]) -> list[str]:
    return [c["kind"] for c in summary["clauses"]]


@then(
    parsers.parse("the summary reads rain from about 11 PM, then gusts to 30 mph tomorrow morning")
)
def check_rain_then_gust(summary: dict[str, Any]) -> None:
    assert kinds(summary) == ["rain_start", "gust"]
    rain, gust = summary["clauses"]
    assert rain["at"] == "2026-12-25T23:00:00+00:00"
    assert gust["at"] == "2026-12-26T08:00:00+00:00"
    assert round(gust["value"] * 2.23694) == 30


@then("the first clause is the warning")
def check_warning(summary: dict[str, Any]) -> None:
    first = summary["clauses"][0]
    assert first["kind"] == "warning"
    assert first["value"] == "Gale Warning"
    assert first["until"] == (NOW + timedelta(hours=20)).isoformat()
    assert kinds(summary)[1] == "rain_start"


@then("the summary is dry and calm, then the king tide")
def check_dry(summary: dict[str, Any]) -> None:
    assert kinds(summary) == ["dry", "king_tide"]
    assert summary["clauses"][1]["value"] == 3.4
