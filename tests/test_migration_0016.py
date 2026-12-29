"""TASK-0122: the Kp forecast migration upgrades and downgrades cleanly."""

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


def test_0016_adds_and_removes_the_kp_table(tmp_path: Path) -> None:
    db = tmp_path / "weather.db"
    url = f"sqlite+aiosqlite:///{db}"
    upgrade(url, "0015")
    assert "kp_forecast" not in tables(db)
    upgrade(url, "0016")
    assert "kp_forecast" in tables(db)
    command.downgrade(alembic_config(url), "0015")
    assert "kp_forecast" not in tables(db)
    upgrade(url)
    assert "kp_forecast" in tables(db)
