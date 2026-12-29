"""TASK-0118: the forecast-selection migration upgrades and downgrades cleanly."""

from __future__ import annotations

from pathlib import Path

import sqlalchemy as sa
from alembic import command

from observations.migrate import alembic_config, upgrade


def tables(path: Path) -> set[str]:
    engine = sa.create_engine(f"sqlite:///{path}")
    try:
        return set(sa.inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_0015_adds_and_removes_forecast_selection(tmp_path: Path) -> None:
    db = tmp_path / "weather.db"
    url = f"sqlite+aiosqlite:///{db}"
    upgrade(url, "0014")
    assert "forecast_selection" not in tables(db)
    upgrade(url, "0015")
    assert "forecast_selection" in tables(db)
    command.downgrade(alembic_config(url), "0014")
    assert "forecast_selection" not in tables(db)
    upgrade(url)
    assert "forecast_selection" in tables(db)
