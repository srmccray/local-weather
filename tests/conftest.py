"""Shared fixtures: a migrated SQLite database per test (ADR-0018 adapter, no network)."""

from __future__ import annotations

from pathlib import Path

import pytest

from observations.migrate import upgrade


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    url = f"sqlite+aiosqlite:///{tmp_path / 'weather.db'}"
    upgrade(url)
    return url
