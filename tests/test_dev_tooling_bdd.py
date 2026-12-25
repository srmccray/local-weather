"""US-0004 scenarios, driven through the real `scripts/dev.py` CLI as a subprocess."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

ROOT = Path(__file__).resolve().parents[1]
DEV = [sys.executable, str(ROOT / "scripts" / "dev.py")]

scenarios("dev_tooling.feature")


@given("a free local port", target_fixture="port")
def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture
def stack(request: pytest.FixtureRequest) -> Iterator[list[subprocess.Popen[bytes]]]:
    procs: list[subprocess.Popen[bytes]] = []
    yield procs
    for p in procs:
        p.terminate()
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()


@when("running dev.py up with --db sqlite --offline --no-web", target_fixture="health")
def run_up(port: int, stack: list[subprocess.Popen[bytes]], tmp_path: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k != "PROVIDER_MODE"}
    env["DATABASE_URL"] = f"sqlite+aiosqlite:///{tmp_path / 'dev.db'}"
    cmd = [*DEV, "up", "--db", "sqlite", "--offline", "--no-web", "--port", str(port)]
    stack.append(
        subprocess.Popen(
            cmd, cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    )
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            return httpx.get(f"http://127.0.0.1:{port}/healthz", timeout=1).json()
        except httpx.HTTPError:
            time.sleep(0.2)
    raise AssertionError("API did not start within 30 s")


@then(parsers.parse('GET /healthz reports provider_mode "{mode}" and database "{db}"'))
def check_health(health: dict[str, str], mode: str, db: str) -> None:
    assert health["provider_mode"] == mode
    assert health["database"] == db


@given("a PATH without Node.js", target_fixture="env")
def path_without_node(tmp_path: Path) -> dict[str, str]:
    return {**os.environ, "PATH": str(tmp_path)}


@when("running dev.py doctor --json", target_fixture="report")
def run_doctor(env: dict[str, str]) -> dict[str, object]:
    done = subprocess.run(
        [*DEV, "doctor", "--json"], cwd=ROOT, env=env, capture_output=True, text=True
    )
    assert done.returncode == 1
    return json.loads(done.stdout)


@then(parsers.parse('the JSON report marks the "{name}" check "{status}" with a remediation hint'))
def check_marked(report: dict[str, list[dict[str, str]]], name: str, status: str) -> None:
    check = next(c for c in report["checks"] if c["name"] == name)
    assert check["status"] == status
    assert "Node.js" in check["hint"]


@then(parsers.parse('the overall status is "{status}"'))
def check_overall(report: dict[str, str], status: str) -> None:
    assert report["status"] == status
