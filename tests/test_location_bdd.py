"""US-0008 scenarios via the HTTP frontdoor and the leak-check CLI.

The "precise" location is a public landmark (the Space Needle), never the home.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from pytest_bdd import given, scenarios, then, when

from composition.app import create_app
from core.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
LANDMARK_LAT, LANDMARK_LON = "47.6205063", "-122.3492774"

scenarios("location_privacy.feature")


@given("HOME_LAT/HOME_LON set to a precise test location", target_fixture="client")
def precise_client(monkeypatch) -> TestClient:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("HOME_LAT", LANDMARK_LAT)
    monkeypatch.setenv("HOME_LON", LANDMARK_LON)
    return TestClient(create_app(Settings(_env_file=None)))


@when("an anonymous client calls GET /api/v1/location", target_fixture="body")
def call_location(client: TestClient) -> dict[str, object]:
    response = client.get("/api/v1/location")
    assert response.status_code == 200
    return response.json()


@then("latitude and longitude are rounded to at most 2 decimals and the label is the town name")
def check_rounded(body: dict[str, object]) -> None:
    assert body == {
        "label": "Greenbank, WA",
        "latitude": 47.62,
        "longitude": -122.35,
        "precision": "public",
        "elevation_m": None,
    }
    assert LANDMARK_LAT[:6] not in str(body)


def git_repo(tmp_path: Path, files: dict[str, str]) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    return tmp_path


@given("a tracked file containing the configured precise coordinates", target_fixture="repo")
def leaky_repo(tmp_path: Path) -> Path:
    return git_repo(
        tmp_path,
        {"notes.md": f"station near {LANDMARK_LAT[:8]}, {LANDMARK_LON}\n", "ok.txt": "48.09\n"},
    )


@given("a repository whose tracked files only hold town-level coordinates", target_fixture="repo")
def clean_repo(tmp_path: Path) -> Path:
    return git_repo(tmp_path, {"README.md": "Greenbank, WA 98253 (48.09, -122.58)\n"})


@when("running check_location_leak.py", target_fixture="result")
def run_leak_check(repo: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "HOME_LAT": LANDMARK_LAT, "HOME_LON": LANDMARK_LON}
    cmd = [sys.executable, str(ROOT / "scripts" / "check_location_leak.py"), "--root", str(repo)]
    return subprocess.run(cmd, env=env, capture_output=True, text=True)


@then("it exits non-zero and names the file")
def check_named(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 1
    assert "notes.md" in result.stderr
    assert "ok.txt" not in result.stderr


@then("it exits zero")
def check_clean(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 0, result.stderr
