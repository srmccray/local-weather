"""US-0001: CI tooling never ships in the runtime export (ADR-0017)."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv not installed")
def test_platform_ci_stays_out_of_runtime_export() -> None:
    out = subprocess.run(
        ["uv", "export", "--frozen", "--no-dev", "--no-editable", "--no-hashes"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "platform-ci" not in out
    assert "fastapi" in out
