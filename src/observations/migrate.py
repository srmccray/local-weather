"""Programmatic Alembic entry point; migrations ship inside the package."""

from __future__ import annotations

from alembic import command
from alembic.config import Config

from core.database_url import to_async_url


def alembic_config(database_url: str) -> Config:
    config = Config()
    config.set_main_option("script_location", "observations:migrations")
    config.set_main_option("sqlalchemy.url", to_async_url(database_url).replace("%", "%%"))
    return config


def upgrade(database_url: str, revision: str = "head") -> None:
    command.upgrade(alembic_config(database_url), revision)
