"""TASK-0117: a dry routine METAR is 0 mm, not unreported."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from providers.nws_normalize import parse_observation, routine_dry

GROUPS = st.sampled_from(["T00610044", "CIG 003V006", "RAB37", "60000", "10083", "53016"])
ROUTINE_HEAD = "KPAE 250153Z 12011KT 10SM BKN030 06/04 A2976 RMK"


@given(
    st.sampled_from(["AO2", "AO2A"]),
    st.sampled_from(["SLP083", "SLPNO"]),
    st.lists(GROUPS, max_size=4),
)
def test_a_routine_automated_report_without_a_precipitation_group_is_dry(
    station_type: str, slp: str, extra: list[str]
) -> None:
    """TASK-0117: an AO2 routine METAR with no Prrrr and no PNO reported no precipitation."""
    assert routine_dry(" ".join([ROUTINE_HEAD, station_type, slp, *extra]))


@given(
    st.sampled_from(["AO2", "AO2A", "AO1", ""]),
    st.sampled_from(["SLP083", "SLPNO", ""]),
    st.sampled_from(["P0000", "P0012", "PNO", ""]),
    st.lists(GROUPS, max_size=4),
)
def test_dry_needs_every_part(station_type: str, slp: str, precip: str, extra: list[str]) -> None:
    raw = " ".join(g for g in [ROUTINE_HEAD, station_type, slp, precip, *extra] if g)
    expected = station_type in ("AO2", "AO2A") and slp != "" and precip == ""
    assert routine_dry(raw) is expected


def test_dry_needs_a_raw_message_with_remarks() -> None:
    assert not routine_dry(None)
    assert not routine_dry("")
    assert not routine_dry("KPAE 250153Z 12011KT 10SM BKN030 06/04 A2976")
    # A group that only looks like Prrrr in the body does not count: remarks only.
    assert routine_dry("KPAE 250153Z P0012 RMK AO2 SLP083")


def observation_payload(raw: str, precip: float | None) -> dict[str, object]:
    return {
        "properties": {
            "timestamp": "2026-12-25T01:53:00+00:00",
            "rawMessage": raw,
            "precipitationLastHour": {"unitCode": "wmoUnit:mm", "value": precip},
        }
    }


def test_parse_observation_reads_a_dry_routine_hour_as_zero() -> None:
    dry = f"{ROUTINE_HEAD} AO2 SLP083 T00560044"
    assert parse_observation(observation_payload(dry, None), "KNUW").precip_last_hour_mm == 0.0
    # A reported value is kept; a SPECI (no SLP) and a five-minute report stay unreported.
    wet = f"{ROUTINE_HEAD} AO2 SLP083 P0005"
    assert parse_observation(observation_payload(wet, 1.3), "KNUW").precip_last_hour_mm == 1.3
    speci = "KNUW 250109Z 11009KT 10SM FEW008 06/05 A2976 RMK AO2 T00610050"
    assert parse_observation(observation_payload(speci, None), "KNUW").precip_last_hour_mm is None
    assert parse_observation(observation_payload("", None), "KPAE").precip_last_hour_mm is None
