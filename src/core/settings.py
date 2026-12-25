"""Process settings shared by every bounded context (ADR-0013, ADR-0022)."""

from __future__ import annotations

from functools import lru_cache
from zoneinfo import ZoneInfo, available_timezones

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_TZ = "America/Los_Angeles"
ENVIRONMENTS = frozenset({"local", "test", "prod"})


def validate_timezone(value: str) -> str:
    """Return ``value`` if it names an IANA timezone, else raise ``ValueError``."""
    if value not in available_timezones():
        raise ValueError(f"unknown IANA timezone: {value!r}")
    return value


def validate_environment(value: str) -> str:
    """Return ``value`` if it is a known deployment environment, else raise ``ValueError``."""
    if value not in ENVIRONMENTS:
        raise ValueError(f"environment must be one of {sorted(ENVIRONMENTS)}")
    return value


class Settings(BaseSettings):
    """Immutable runtime configuration read from the environment.

    Precise home coordinates are deliberately absent here; they arrive with
    the location value object in TASK-0008 (ADR-0021).
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", frozen=True)

    app_version: str = "0.1.0"
    environment: str = "local"
    home_tz: str = DEFAULT_TZ

    @field_validator("home_tz")
    @classmethod
    def _known_timezone(cls, value: str) -> str:
        return validate_timezone(value)

    @field_validator("environment")
    @classmethod
    def _known_environment(cls, value: str) -> str:
        return validate_environment(value)

    @property
    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.home_tz)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
