"""ADR-0009 properties for core.settings."""

from zoneinfo import available_timezones

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from core.settings import (
    DEFAULT_TZ,
    ENVIRONMENTS,
    PROVIDER_MODES,
    Settings,
    database_kind,
    validate_environment,
    validate_provider_mode,
    validate_timezone,
)

ZONES = sorted(available_timezones())


@given(st.sampled_from(ZONES), st.sampled_from(["local", "test", "prod"]))
def test_valid_settings_round_trip(tz: str, env: str) -> None:
    secrets = {
        "bff_state_signing_key": "k" * 32,
        "owner_emails": "owner@example.com",
        "site_session_keys": "{}",
    }
    s = Settings(home_tz=tz, environment=env, **(secrets if env == "prod" else {}))
    assert s.home_tz == tz
    assert s.zone.key == tz
    assert Settings(**s.model_dump()) == s


@given(st.text(min_size=1).filter(lambda t: t not in available_timezones()))
def test_unknown_timezones_are_rejected(tz: str) -> None:
    with pytest.raises(ValidationError):
        Settings(home_tz=tz)


@given(st.text().filter(lambda t: t not in {"local", "test", "prod"}))
def test_unknown_environments_are_rejected(env: str) -> None:
    with pytest.raises(ValidationError):
        Settings(environment=env)


def test_defaults_target_greenbank_timezone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HOME_TZ", raising=False)
    assert Settings(_env_file=None).home_tz == DEFAULT_TZ == "America/Los_Angeles"


def test_settings_are_immutable() -> None:
    s = Settings()
    with pytest.raises(ValidationError):
        s.home_tz = "UTC"  # type: ignore[misc]


@given(st.sampled_from(ZONES))
def test_validate_timezone_is_identity_on_known_zones(tz: str) -> None:
    assert validate_timezone(tz) == tz


@given(st.sampled_from(sorted(ENVIRONMENTS)))
def test_validate_environment_is_identity_on_known_values(env: str) -> None:
    assert validate_environment(env) == env


def test_validators_reject_unknown_values() -> None:
    with pytest.raises(ValueError, match="unknown IANA timezone"):
        validate_timezone("Mars/Olympus_Mons")
    with pytest.raises(ValueError, match="environment must be one of"):
        validate_environment("staging")


@given(st.sampled_from(sorted(PROVIDER_MODES)))
def test_provider_modes_round_trip(mode: str) -> None:
    assert validate_provider_mode(mode) == mode
    assert Settings(provider_mode=mode).provider_mode == mode


@given(st.text().filter(lambda t: t not in PROVIDER_MODES))
def test_unknown_provider_modes_are_rejected(mode: str) -> None:
    with pytest.raises(ValidationError):
        Settings(provider_mode=mode)
    with pytest.raises(ValueError, match="provider_mode must be one of"):
        validate_provider_mode(mode)


@pytest.mark.parametrize(
    ("url", "kind"),
    [
        ("sqlite+aiosqlite:///./.local/weather.db", "sqlite"),
        ("sqlite:///:memory:", "sqlite"),
        ("postgresql+asyncpg://u:p@h/db", "postgres"),
        ("postgres://u:p@h/db", "postgres"),
        ("POSTGRESQL://h/db", "postgres"),
        ("sqlite+pysqlite+extra:///x.db", "sqlite"),
        ("mysql://h/db", "unknown"),
        ("", "unknown"),
    ],
)
def test_database_kind(url: str, kind: str) -> None:
    assert database_kind(url) == kind
    assert Settings(database_url=url).database == kind
