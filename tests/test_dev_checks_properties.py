"""ADR-0009 properties for the doctor report (scripts/dev_checks.py)."""

from __future__ import annotations

import json
import socket
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from scripts.dev_checks import (
    ROOT,
    STATUSES,
    Check,
    check_node_version,
    check_path,
    check_port,
    check_python,
    check_tool,
    overall_status,
    parse_node_major,
    report_json,
)

checks = st.lists(
    st.builds(Check, name=st.text(min_size=1), status=st.sampled_from(STATUSES), detail=st.text()),
)


@given(checks)
def test_overall_status_is_the_worst_status(cs: list[Check]) -> None:
    expected = (
        "fail"
        if any(c.status == "fail" for c in cs)
        else ("warn" if any(c.status == "warn" for c in cs) else "ok")
    )
    assert overall_status(cs) == expected


@given(checks)
def test_report_is_valid_deterministic_json(cs: list[Check]) -> None:
    text = report_json(cs)
    assert text == report_json(list(cs))
    doc = json.loads(text)
    assert doc["status"] == overall_status(cs)
    assert [c["name"] for c in doc["checks"]] == [c.name for c in cs]


@given(st.permutations(["ok", "warn", "fail", "ok"]))
def test_overall_status_ignores_order(order: list[str]) -> None:
    assert overall_status([Check(str(i), s, "") for i, s in enumerate(order)]) == "fail"


def test_empty_report_is_ok() -> None:
    assert overall_status([]) == "ok"


@given(st.integers(min_value=0, max_value=40), st.integers(min_value=0, max_value=99))
def test_python_threshold(major: int, minor: int) -> None:
    status = check_python((major, minor)).status
    assert status == ("ok" if (major, minor) >= (3, 13) else "fail")


@given(st.integers(min_value=0, max_value=60), st.integers(min_value=0, max_value=30))
def test_node_version_threshold(major: int, minor: int) -> None:
    text = f"v{major}.{minor}.0\n"
    assert parse_node_major(text) == major
    assert check_node_version(text).status == ("ok" if major >= 22 else "fail")


def test_node_version_edge_cases() -> None:
    assert check_node_version(None).status == "fail"
    assert check_node_version("garbage").status == "fail"
    assert check_node_version("v22.0.0").status == "ok"
    assert check_node_version("v21.9.9").status == "fail"
    assert parse_node_major("garbage") is None


def test_check_tool_reports_hint_only_on_failure() -> None:
    ok = check_tool("uv", "hint", which=lambda _: "/bin/uv")
    missing = check_tool("uv", "install uv", which=lambda _: None)
    assert (ok.status, ok.hint) == ("ok", "")
    assert (missing.status, missing.hint) == ("fail", "install uv")


def assert_well_formed(check: Check, name: str) -> None:
    assert check.name == name
    assert check.detail
    assert bool(check.hint) == (check.status != "ok")


@given(st.integers(min_value=0, max_value=40), st.integers(min_value=0, max_value=99))
def test_python_check_is_well_formed(major: int, minor: int) -> None:
    check = check_python((major, minor))
    assert_well_formed(check, "python")
    assert check.detail == f"Python {major}.{minor}"


def test_python_boundary_is_inclusive() -> None:
    assert check_python((3, 13)).status == "ok"
    assert check_python((3, 12)).status == "fail"
    assert "uv python install 3.13" in check_python((3, 12)).hint


@given(st.sampled_from(["uv", "node", "npm"]), st.booleans())
def test_tool_check_is_well_formed(name: str, present: bool) -> None:
    seen: list[str] = []

    def which(tool: str) -> str | None:
        seen.append(tool)
        return f"/opt/bin/{tool}" if present else None

    check = check_tool(name, f"install {name}", which=which)
    assert seen == [name]
    assert_well_formed(check, name)
    assert check.detail == (f"/opt/bin/{name}" if present else f"`{name}` not found on PATH")


@given(st.one_of(st.none(), st.integers(min_value=0, max_value=60).map(lambda m: f"v{m}.1.0\n")))
def test_node_version_check_is_well_formed(text: str | None) -> None:
    check = check_node_version(text)
    assert_well_formed(check, "node-version")
    if text is not None:
        assert check.detail == text.strip()
    assert "Node.js 22" in check.hint or check.status == "ok"


def test_report_json_is_pretty_and_sorted() -> None:
    text = report_json([Check("b", "ok", "d")])
    assert text.startswith('{\n  "checks": [\n    {\n      "detail": "d",')
    assert text.index('"checks"') < text.index('"status"')


def test_check_path_reports_present_and_missing(tmp_path: Path) -> None:
    marker = ROOT / ".dev-check-marker"
    marker.touch()
    try:
        present = check_path("marker", marker, "hint")
    finally:
        marker.unlink()
    assert (present.name, present.status, present.detail, present.hint) == (
        "marker",
        "ok",
        ".dev-check-marker",
        "",
    )
    outside = check_path("tmp", tmp_path, "hint")
    assert (outside.status, outside.detail) == ("ok", str(tmp_path))
    missing = check_path("env", tmp_path / ".env", "copy it", missing="fail")
    assert (missing.name, missing.status, missing.detail, missing.hint) == (
        "env",
        "fail",
        ".env missing",
        "copy it",
    )
    assert check_path("env", tmp_path / ".env", "copy it").status == "warn"


def test_check_port_detects_listeners() -> None:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        busy = check_port(port)
        assert (busy.name, busy.status, busy.hint) == (
            f"port-{port}",
            "warn",
            f"Stop the process on :{port}",
        )
        assert busy.detail == f"port {port} is in use"
    free = check_port(port)
    assert (free.name, free.status, free.detail, free.hint) == (
        f"port-{port}",
        "ok",
        f"port {port} is free",
        "",
    )
