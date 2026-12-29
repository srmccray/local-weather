"""TASK-0108: the ledger-classification migration upgrades and downgrades cleanly."""

from __future__ import annotations

from pathlib import Path

import sqlalchemy as sa
from alembic import command

from observations.migrate import alembic_config, upgrade


def columns(path: Path) -> set[str]:
    engine = sa.create_engine(f"sqlite:///{path}")
    try:
        return {c["name"] for c in sa.inspect(engine).get_columns("ingestion_runs")}
    finally:
        engine.dispose()


def test_0014_adds_and_removes_the_failure_columns(tmp_path: Path) -> None:
    db = tmp_path / "weather.db"
    url = f"sqlite+aiosqlite:///{db}"
    added = {"error_class", "http_status", "attempts"}
    upgrade(url, "0013")
    assert not added & columns(db)
    upgrade(url, "0014")
    assert added <= columns(db)
    command.downgrade(alembic_config(url), "0013")
    assert not added & columns(db)
    upgrade(url)
    assert added <= columns(db)
