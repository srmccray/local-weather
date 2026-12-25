"""Pure doctor checks for scripts/dev.py (US-0004). No side effects beyond probing."""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUSES = ("ok", "warn", "fail")
MIN_PYTHON = (3, 13)
MIN_NODE_MAJOR = 22


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str
    hint: str = ""


def overall_status(checks: list[Check]) -> str:
    """Worst status wins: any ``fail`` -> ``fail``, else any ``warn`` -> ``warn``."""
    worst = 0
    for check in checks:
        worst = max(worst, STATUSES.index(check.status))
    return STATUSES[worst]


def report_json(checks: list[Check]) -> str:
    return json.dumps(
        {"status": overall_status(checks), "checks": [asdict(c) for c in checks]},
        indent=2,
        sort_keys=True,
    )


def check_python(version: tuple[int, int] = sys.version_info[:2]) -> Check:
    found = f"{version[0]}.{version[1]}"
    if version >= MIN_PYTHON:
        return Check("python", "ok", f"Python {found}")
    return Check(
        "python", "fail", f"Python {found}", "Install Python 3.13 with `uv python install 3.13`"
    )


def check_tool(name: str, hint: str, which: Callable[[str], str | None] = shutil.which) -> Check:
    path = which(name)
    if path:
        return Check(name, "ok", path)
    return Check(name, "fail", f"`{name}` not found on PATH", hint)


def parse_node_major(version_text: str) -> int | None:
    text = version_text.strip().lstrip("v")
    head = text.partition(".")[0]
    return int(head) if head.isdigit() else None


def check_node_version(version_text: str | None) -> Check:
    if version_text is None:
        return Check("node-version", "fail", "node not runnable", "Install Node.js 22 LTS")
    major = parse_node_major(version_text)
    if major is not None and major >= MIN_NODE_MAJOR:
        return Check("node-version", "ok", version_text.strip())
    return Check("node-version", "fail", version_text.strip(), "Install Node.js 22 LTS or newer")


def check_port(port: int) -> Check:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        in_use = sock.connect_ex(("127.0.0.1", port)) == 0
    if in_use:
        return Check(
            f"port-{port}", "warn", f"port {port} is in use", f"Stop the process on :{port}"
        )
    return Check(f"port-{port}", "ok", f"port {port} is free")


def check_path(name: str, path: Path, hint: str, missing: str = "warn") -> Check:
    if path.exists():
        return Check(
            name, "ok", str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
        )
    return Check(name, missing, f"{path.name} missing", hint)


def node_version() -> str | None:
    node = shutil.which("node")
    if not node:
        return None
    done = subprocess.run([node, "--version"], capture_output=True, text=True, check=False)
    return done.stdout if done.returncode == 0 else None


def run_checks() -> list[Check]:
    return [
        check_python(),
        check_tool("uv", "Install uv: https://docs.astral.sh/uv/"),
        check_tool("node", "Install Node.js 22 LTS (for example with `brew install node@22`)"),
        check_node_version(node_version()),
        check_tool("npm", "npm ships with Node.js 22"),
        check_path(
            "web-deps", ROOT / "web" / "node_modules", "Run `npm --prefix web ci --ignore-scripts`"
        ),
        check_path(
            ".env", ROOT / ".env", "Optional: copy `.env.example` to `.env` for local overrides"
        ),
        check_port(8100),
        check_port(5173),
    ]
