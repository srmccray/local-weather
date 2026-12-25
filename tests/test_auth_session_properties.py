"""ADR-0009 properties for composition.auth_session, the settings guards and the SSM overlay."""

from __future__ import annotations

import base64
import hashlib
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from composition.auth_session import (
    STATE_TTL_SECONDS,
    csrf_matches,
    decode_signed_state,
    encode_signed_state,
    generate_pkce_pair,
    is_owner,
    sanitize_return_to,
)
from composition.runtime_config import build_settings
from core.settings import (
    EPHEMERAL_STATE_KEY,
    Settings,
    parse_owner_emails,
    validate_runtime_secrets,
)
from core.ssm import load_ssm_parameters, short_name

KEY = "k" * 32
NOW = 1_800_000_000
tokens = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_", min_size=1
)
paths = st.text(min_size=0, max_size=40).map(lambda t: "/" + t.lstrip("/\\"))


@given(tokens, tokens, paths)
def test_state_round_trips(state: str, verifier: str, return_to: str) -> None:
    signed = encode_signed_state(
        KEY, state=state, code_verifier=verifier, return_to=return_to, now_ts=NOW
    )
    decoded = decode_signed_state(KEY, signed, now_ts=NOW + STATE_TTL_SECONDS)
    assert decoded == {
        "state": state,
        "code_verifier": verifier,
        "return_to": sanitize_return_to(return_to),
    }


@given(tokens, st.data())
def test_any_tampered_byte_fails_closed(state: str, data: st.DataObject) -> None:
    signed = encode_signed_state(KEY, state=state, code_verifier="v", return_to="/", now_ts=NOW)
    index = data.draw(st.integers(min_value=0, max_value=len(signed) - 1))
    replacement = data.draw(st.sampled_from("AQZaqz09-_.").filter(lambda c: c != signed[index]))
    tampered = signed[:index] + replacement + signed[index + 1 :]
    with pytest.raises(ValueError):
        decode_signed_state(KEY, tampered, now_ts=NOW)


def test_state_rejections_name_the_reason() -> None:
    signed = encode_signed_state(KEY, state="s", code_verifier="v", return_to="/x", now_ts=NOW)
    with pytest.raises(ValueError, match="expired"):
        decode_signed_state(KEY, signed, now_ts=NOW + STATE_TTL_SECONDS + 1)
    with pytest.raises(ValueError, match="signature"):
        decode_signed_state("other-key", signed, now_ts=NOW)
    with pytest.raises(ValueError, match="malformed"):
        decode_signed_state(KEY, "no-dot-here", now_ts=NOW)
    with pytest.raises(ValueError, match="malformed"):
        decode_signed_state(KEY, "", now_ts=NOW)
    with pytest.raises(ValueError, match="malformed"):
        decode_signed_state(KEY, f"{signed}.extra", now_ts=NOW)
    junk = base64.urlsafe_b64encode(b'{"state": "s"}').rstrip(b"=").decode()
    from composition.auth_session import sign

    with pytest.raises(ValueError, match="corrupt"):
        decode_signed_state(KEY, f"{junk}.{sign(KEY, junk)}", now_ts=NOW)
    with pytest.raises(ValueError, match="corrupt"):
        decode_signed_state(KEY, f"%%%.{sign(KEY, '%%%')}", now_ts=NOW)
    no_return = base64.urlsafe_b64encode(b'{"code_verifier":"v","exp":1,"state":"s"}').decode()
    with pytest.raises(ValueError, match="corrupt"):
        decode_signed_state(KEY, f"{no_return}.{sign(KEY, no_return)}", now_ts=0)


def test_state_cookie_is_compact_sorted_json() -> None:
    signed = encode_signed_state(KEY, state="s", code_verifier="v", return_to="/x", now_ts=NOW)
    encoded = signed.split(".")[0]
    raw = base64.urlsafe_b64decode(encoded + "==")
    exp = NOW + STATE_TTL_SECONDS
    assert raw == f'{{"code_verifier":"v","exp":{exp},"return_to":"/x","state":"s"}}'.encode()


@given(st.text(max_size=60))
def test_return_to_is_always_a_safe_relative_path(raw: str) -> None:
    safe = sanitize_return_to(raw)
    assert safe.startswith("/") and not safe.startswith(("//", "/\\"))
    assert all(32 <= ord(c) != 127 for c in safe)
    assert sanitize_return_to(safe) == safe


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, "/"),
        ("", "/"),
        ("/owner", "/owner"),
        ("  /owner?x=1 ", "/owner?x=1"),
        ("https://evil.example", "/"),
        ("//evil.example", "/"),
        ("/\\evil.example", "/"),
        ("/a\nb", "/"),
        ("/a\x7fb", "/"),
        ("/a b", "/a b"),
        ("/~", "/~"),
    ],
)
def test_return_to_examples(raw: str | None, expected: str) -> None:
    assert sanitize_return_to(raw) == expected


@given(tokens)
def test_pkce_challenge_is_s256_of_the_verifier(verifier: str) -> None:
    raw, challenge = generate_pkce_pair(verifier)
    expected = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=")
    assert raw == verifier and challenge == expected.decode()
    assert "=" not in challenge and len(challenge) == 43


def test_generated_pkce_verifiers_are_long_and_fresh() -> None:
    first, second = generate_pkce_pair()[0], generate_pkce_pair()[0]
    assert first != second and len(first) == 64


@given(tokens)
def test_csrf_requires_matching_non_empty_values(value: str) -> None:
    assert csrf_matches(value, value)
    assert not csrf_matches(value, value + "x")
    assert not csrf_matches(None, value) and not csrf_matches(value, None)
    assert not csrf_matches("", "")


emails = st.emails()


@given(st.lists(emails, min_size=1, max_size=4), emails)
def test_owner_allowlist_is_exact_and_case_insensitive(owners: list[str], other: str) -> None:
    allow = parse_owner_emails(" , ".join(o.upper() for o in owners) + ",,")
    assert allow == frozenset(o.lower() for o in owners)
    for owner in owners:
        assert is_owner(f"  {owner.swapcase()} ", allow)
    assert is_owner(other, allow) == (other.lower() in allow)
    assert not is_owner(None, allow) and not is_owner("", allow)


@given(emails)
def test_empty_allowlist_admits_nobody(email: str) -> None:
    assert parse_owner_emails("") == frozenset()
    assert parse_owner_emails(" , ") == frozenset()
    assert not is_owner(email, frozenset())


def test_runtime_secret_guards() -> None:
    validate_runtime_secrets("prod", "key", "owner@example.com", "/local-weather/prod", True, "{}")
    with pytest.raises(ValueError, match="SITE_SESSION_KEYS"):
        validate_runtime_secrets("prod", "key", "owner@example.com", "", True, "  ")
    validate_runtime_secrets("local", "", "", "", False)
    validate_runtime_secrets("test", "", "", "", True)
    with pytest.raises(ValueError, match="BFF_STATE_SIGNING_KEY"):
        validate_runtime_secrets("prod", "  ", "owner@example.com", "", True)
    with pytest.raises(ValueError, match="OWNER_EMAILS"):
        validate_runtime_secrets("prod", "key", " , ", "", True)
    with pytest.raises(ValueError, match="ENVIRONMENT=local"):
        validate_runtime_secrets("local", "", "", "", True)
    with pytest.raises(ValueError, match="ENVIRONMENT=local"):
        validate_runtime_secrets("local", "", "", "/local-weather/prod", False)
    validate_runtime_secrets("local", "", "", "   ", False)


def test_settings_secret_properties_and_repr() -> None:
    local = Settings(_env_file=None)
    assert local.state_signing_key == EPHEMERAL_STATE_KEY and len(EPHEMERAL_STATE_KEY) >= 32
    assert not local.secure_cookies and local.owners == frozenset()
    prod = Settings(
        _env_file=None,
        environment="prod",
        bff_state_signing_key="s3cret-key",
        owner_emails="Owner@Example.com",
        site_session_keys='{"active":"k","keys":{"k":"s3cret-site"}}',
    )
    assert prod.secure_cookies and prod.state_signing_key == "s3cret-key"
    assert prod.owners == frozenset({"owner@example.com"})
    assert "s3cret" not in repr(prod) and "owner@" not in repr(prod).lower()
    assert Settings(_env_file=None, cookie_secure=True).secure_cookies


class FakeSsm:
    """Minimal SSM client double at the boto3 port boundary."""

    def __init__(self, pages: list[list[dict[str, str]]]) -> None:
        self.pages, self.calls = pages, []

    def get_paginator(self, name: str) -> FakeSsm:
        assert name == "get_parameters_by_path"
        return self

    def paginate(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.calls.append(kwargs)
        return [{"Parameters": page} if page else {} for page in self.pages]


def test_ssm_overlay_reads_every_page_with_decryption() -> None:
    fake = FakeSsm(
        [
            [{"Name": "/local-weather/prod/OWNER_EMAILS", "Value": "owner@example.com"}],
            [
                {"Name": "/local-weather/prod/bff_state_signing_key", "Value": "k"},
                {"Name": "", "Value": "x"},
                {"Value": "nameless"},
                {"Name": "/local-weather/prod/EMPTY"},
            ],
            [],
        ]
    )
    values = load_ssm_parameters(" /local-weather/prod ", fake)
    assert values == {
        "OWNER_EMAILS": "owner@example.com",
        "BFF_STATE_SIGNING_KEY": "k",
        "EMPTY": "",
    }
    assert fake.calls == [
        {"Path": "/local-weather/prod/", "Recursive": False, "WithDecryption": True}
    ]
    assert load_ssm_parameters("  ", fake) == {}
    load_ssm_parameters("/already/", fake)
    assert fake.calls[-1]["Path"] == "/already/"
    assert short_name("/a/", "/b/X") == "/B/X"


def test_build_settings_without_a_prefix_uses_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SSM_PARAMETER_PREFIX", raising=False)
    settings = build_settings(environment="test", owner_emails="owner@example.com")
    assert settings.environment == "test" and settings.ssm_parameter_prefix == ""


def test_build_settings_overlays_ssm_beneath_explicit_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SSM_PARAMETER_PREFIX", "/local-weather/prod")
    monkeypatch.setenv("AWS_REGION", "us-west-2")
    fake = FakeSsm(
        [
            [
                {"Name": "/local-weather/prod/ENVIRONMENT", "Value": "prod"},
                {"Name": "/local-weather/prod/BFF_STATE_SIGNING_KEY", "Value": "from-ssm"},
                {"Name": "/local-weather/prod/OWNER_EMAILS", "Value": "Owner@Example.com"},
                {"Name": "/local-weather/prod/HOME_TZ", "Value": "UTC"},
                {"Name": "/local-weather/prod/SITE_SESSION_KEYS", "Value": "{}"},
            ]
        ]
    )
    settings = build_settings(ssm_client=fake, _env_file=None, home_tz="America/Chicago")
    assert settings.environment == "prod" and settings.state_signing_key == "from-ssm"
    assert settings.owners == frozenset({"owner@example.com"})
    assert settings.home_tz == "America/Chicago"
    assert settings.ssm_parameter_prefix == "/local-weather/prod"
    assert settings.aws_region == "us-west-2"
    assert fake.calls[0]["Path"] == "/local-weather/prod/"
    monkeypatch.delenv("AWS_REGION")
    assert build_settings(ssm_client=fake, _env_file=None).aws_region == "us-east-1"
    explicit = build_settings(ssm_client=fake, _env_file=None, aws_region="eu-west-1")
    assert explicit.aws_region == "eu-west-1"
    with pytest.raises(ValueError, match="ENVIRONMENT=local"):
        build_settings(ssm_client=fake, _env_file=None, ssm_parameter_prefix="/other/stage")
    assert fake.calls[-1]["Path"] == "/other/stage/"


segments = st.text(
    alphabet=st.characters(min_codepoint=33, max_codepoint=0x2FFF, exclude_characters="/\\?#%"),
    min_size=1,
    max_size=12,
)
queries = st.dictionaries(segments, segments, max_size=3)


@given(st.lists(segments, max_size=4), queries)
def test_spa_resume_return_to_survives_sanitizing(parts: list[str], query: dict[str, str]) -> None:
    """The SPA's resumeUrl (TASK-0040) sends location.pathname + search as return_to."""
    from urllib.parse import parse_qs, quote, urlencode, urlsplit

    path = "/" + "/".join(quote(p) for p in parts)
    current = path + (f"?{urlencode(query)}" if query else "")
    sent = f"/api/v1/auth/resume?{urlencode({'return_to': current})}"
    [received] = parse_qs(urlsplit(sent).query)["return_to"]
    assert received == current
    assert sanitize_return_to(received) == current
