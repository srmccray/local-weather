"""Process settings shared by every bounded context (ADR-0013, ADR-0022)."""

from __future__ import annotations

import os
import secrets
from zoneinfo import ZoneInfo, available_timezones

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from core.location import TOWN_ELEVATION_M, TOWN_LAT, TOWN_LON, HomeLocation

DEFAULT_TZ = "America/Los_Angeles"
ENVIRONMENTS = frozenset({"local", "test", "prod"})
PROVIDER_MODES = frozenset({"live", "fixtures"})
DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///./.local/weather.db"
# Per-process key for local/test only; prod must configure BFF_STATE_SIGNING_KEY (validated).
EPHEMERAL_STATE_KEY = secrets.token_urlsafe(32)


def parse_owner_emails(raw: str) -> frozenset[str]:
    """Comma-separated owner allowlist, trimmed and lower-cased; blanks dropped."""
    return frozenset(part.strip().lower() for part in raw.split(",") if part.strip())


def validate_runtime_secrets(
    environment: str,
    signing_key: str,
    owner_emails: str,
    ssm_prefix: str,
    on_lambda: bool,
    site_session_keys: str = "",
) -> None:
    """Fail closed: prod needs real secrets, and local mode never runs on AWS."""
    if environment == "local" and (on_lambda or ssm_prefix.strip()):
        raise ValueError("ENVIRONMENT=local is forbidden inside AWS Lambda or with SSM active")
    if environment == "prod":
        if not signing_key.strip():
            raise ValueError("BFF_STATE_SIGNING_KEY is required in prod")
        if not parse_owner_emails(owner_emails):
            raise ValueError("OWNER_EMAILS is required in prod")
        if not site_session_keys.strip():
            raise ValueError("SITE_SESSION_KEYS is required in prod")


def validate_timezone(value: str) -> str:
    """Return ``value`` if it names an IANA timezone, else raise ``ValueError``."""
    if value not in available_timezones():
        raise ValueError(f"unknown IANA timezone: {value!r}")
    return value


def validate_provider_mode(value: str) -> str:
    """Return ``value`` if it is ``live`` or ``fixtures``, else raise ``ValueError``."""
    if value not in PROVIDER_MODES:
        raise ValueError(f"provider_mode must be one of {sorted(PROVIDER_MODES)}")
    return value


def database_kind(url: str) -> str:
    """Classify a SQLAlchemy URL as ``sqlite``, ``postgres`` or ``unknown``."""
    scheme = url.partition(":")[0].partition("+")[0].lower()
    if scheme == "sqlite":
        return "sqlite"
    if scheme in {"postgres", "postgresql"}:
        return "postgres"
    return "unknown"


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
    provider_mode: str = "live"
    database_url: str = DEFAULT_DATABASE_URL
    # Raw payload archive (ADR-0023): file://<path> locally, s3://<bucket>/<prefix> in prod.
    archive_url: str = "file://.local/archive"
    # Dashboard read models (TASK-0031): s3://<site bucket>/data in prod, set by WeatherStack;
    # file://.local/site/data for dev.py. Empty publishes nothing. DISTRIBUTION_ID gets the
    # one /data/* invalidation per publish.
    read_model_url: str = ""
    distribution_id: str = ""
    # The monitoring topic for collection failure alarms (TASK-0110); unset means no alarms.
    alarm_topic_arn: str = ""
    # Precise home location (ADR-0021): SSM in prod, git-ignored .env locally. repr=False
    # keeps it out of logs and tracebacks; only the signed-in owner sees it (ADR-0026).
    home_lat: float = Field(default=TOWN_LAT, repr=False)
    home_lon: float = Field(default=TOWN_LON, repr=False)
    home_elevation_m: float = Field(default=TOWN_ELEVATION_M, repr=False)
    # Runtime config overlay (movie-ranking-v2 pattern): prod sets only SSM_PARAMETER_PREFIX.
    ssm_parameter_prefix: str = ""
    aws_region: str = "us-east-1"
    # Owner sign-in through identity-service (ADR-0015, TASK-0007).
    identity_issuer: str = "http://127.0.0.1:8000"
    identity_client_id: str = "local-weather-web"
    identity_idp_hint: str = "google"
    identity_jwks_url: str | None = None
    public_base_url: str = "http://localhost:5173"
    cookie_secure: bool = False
    bff_state_signing_key: str = Field(default="", repr=False)
    # The only accounts allowed a session (comma-separated). Never committed (ADR-0021).
    owner_emails: str = Field(default="", repr=False)
    # Edge site-cookie key ring JSON (ADR-0026): SSM SecureString in prod; ephemeral locally.
    site_session_keys: str = Field(default="", repr=False)
    # AirNow (TASK-0015): optional; SSM SecureString in prod, .env locally. Without it the
    # airnow source is not registered. Never logged: it travels as a query parameter.
    airnow_api_key: str = Field(default="", repr=False)

    @field_validator("home_tz")
    @classmethod
    def _known_timezone(cls, value: str) -> str:
        return validate_timezone(value)

    @field_validator("environment")
    @classmethod
    def _known_environment(cls, value: str) -> str:
        return validate_environment(value)

    @field_validator("provider_mode")
    @classmethod
    def _known_provider_mode(cls, value: str) -> str:
        return validate_provider_mode(value)

    @model_validator(mode="after")
    def _runtime_secrets(self) -> Settings:
        validate_runtime_secrets(
            self.environment,
            self.bff_state_signing_key,
            self.owner_emails,
            self.ssm_parameter_prefix,
            bool(os.environ.get("AWS_LAMBDA_FUNCTION_NAME")),
            self.site_session_keys,
        )
        return self

    @property
    def owners(self) -> frozenset[str]:
        return parse_owner_emails(self.owner_emails)

    @property
    def state_signing_key(self) -> str:
        return self.bff_state_signing_key or EPHEMERAL_STATE_KEY

    @property
    def secure_cookies(self) -> bool:
        return self.cookie_secure or self.environment == "prod"

    @property
    def home(self) -> HomeLocation:
        return HomeLocation(self.home_lat, self.home_lon, self.home_elevation_m)

    @property
    def database(self) -> str:
        return database_kind(self.database_url)

    @property
    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.home_tz)
