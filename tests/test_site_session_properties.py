"""ADR-0009 properties for the lw_site cookie and its key ring (TASK-0038)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from composition.site_keys import ReloadingKeyRing, key_ring_source, ssm_loader
from composition.site_session import (
    SITE_TTL_SECONDS,
    SiteKeyRing,
    b64url,
    b64url_decode,
    created_before,
    kid_created_at,
    mint,
    new_kid,
    verify,
)
from core.settings import Settings
from scripts.rotate_site_key import parse_duration

GOLDEN = json.loads((Path(__file__).parent / "fixtures" / "site_cookie_golden.json").read_text())

kids = st.from_regex(r"[A-Za-z0-9_-]{1,32}", fullmatch=True)
secrets_ = st.text(alphabet=st.characters(min_codepoint=33, max_codepoint=0x2FFF), min_size=1)
rings = st.dictionaries(kids, secrets_, min_size=1, max_size=4).flatmap(
    lambda keys: st.sampled_from(sorted(keys)).map(lambda a: SiteKeyRing(active=a, keys=keys))
)
now_ts = st.integers(min_value=1_700_000_000, max_value=2_100_000_000)


def edge_accepts(token: str, kvs: dict[str, str], now_ms: float) -> bool:
    """The pinned platform-cdk viewer-gate.ts checks, step for step, in Python."""
    parts = token.split(".")
    if len(parts) != 3:
        return False
    try:
        header = json.loads(base64.urlsafe_b64decode(parts[0] + "=" * (-len(parts[0]) % 4)))
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
        if header.get("alg") != "HS256" or not isinstance(header.get("kid"), str):
            return False
        if not isinstance(payload.get("exp"), int | float) or payload["exp"] * 1000 <= now_ms:
            return False
        key = kvs[header["kid"]]
    except (ValueError, KeyError, AttributeError):
        return False
    signing_input = f"{parts[0]}.{parts[1]}".encode()
    expected = hmac.new(key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(expected).rstrip(b"=").decode() == parts[2]


@pytest.mark.parametrize("raw", ["YQ", "YWI", "YWJj", "YWJjZA"])
def test_unpadded_segments_decode(raw: str) -> None:
    assert b64url(b64url_decode(raw)) == raw


def test_golden_vector_matches_the_minter_and_the_edge() -> None:
    ring = SiteKeyRing(active=GOLDEN["kid"], keys={GOLDEN["kid"]: GOLDEN["secret"]})
    assert mint(ring, GOLDEN["iat"]) == GOLDEN["token"]
    assert GOLDEN["exp"] == GOLDEN["iat"] + SITE_TTL_SECONDS
    assert edge_accepts(GOLDEN["token"], ring.keys, (GOLDEN["exp"] - 1) * 1000)
    assert not edge_accepts(GOLDEN["token"], ring.keys, GOLDEN["exp"] * 1000)


@given(rings, now_ts, st.integers(min_value=0, max_value=SITE_TTL_SECONDS - 1))
def test_mint_verifies_until_exp(ring: SiteKeyRing, now: int, age: int) -> None:
    token = mint(ring, now)
    assert verify(token, ring, now + age)
    assert edge_accepts(token, ring.keys, (now + age) * 1000)
    assert not verify(token, ring, now + SITE_TTL_SECONDS)
    assert not verify(token, ring, now + SITE_TTL_SECONDS + age)


@given(rings, now_ts, st.data())
def test_any_byte_flip_fails(ring: SiteKeyRing, now: int, data: st.DataObject) -> None:
    token = mint(ring, now)
    index = data.draw(st.integers(min_value=0, max_value=len(token) - 1))
    if token[index] == ".":
        return
    replacement = data.draw(st.sampled_from("ABCabc012-_").filter(lambda c: c != token[index]))
    tampered = token[:index] + replacement + token[index + 1 :]
    assert not verify(tampered, ring, now)
    assert not edge_accepts(tampered, ring.keys, now * 1000)


@given(rings, now_ts, st.emails(), st.text(min_size=3))
def test_payload_identifies_nobody(ring: SiteKeyRing, now: int, email: str, sub: str) -> None:
    token = mint(ring, now)
    header = json.loads(b64url_decode(token.split(".")[0]))
    payload = json.loads(b64url_decode(token.split(".")[1]))
    assert header == {"alg": "HS256", "kid": ring.active}
    assert payload == {"v": 1, "iat": now, "exp": now + SITE_TTL_SECONDS}
    assert email not in token and b64url(email.encode()) not in token


@given(rings)
def test_ring_round_trips_and_hides_secrets(ring: SiteKeyRing) -> None:
    assert SiteKeyRing.parse(ring.dump()) == ring
    assert repr(ring) == f"SiteKeyRing(active={ring.active!r})"


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        "[]",
        '{"keys": {"a": "s"}}',
        '{"active": "a"}',
        '{"active": "b", "keys": {"a": "s"}}',
        '{"active": "a", "keys": {}}',
        '{"active": "a", "keys": {"a": ""}}',
        '{"active": "a b", "keys": {"a b": "s"}}',
        '{"active": 1, "keys": {"a": "s"}}',
        '{"active": "a", "keys": ["a"]}',
        '{"active": "a", "keys": {"a": 5}}',
    ],
)
def test_bad_rings_are_rejected(raw: str) -> None:
    with pytest.raises(ValueError, match=r"key ring|site key"):
        SiteKeyRing.parse(raw)


def test_ring_dump_is_stable_and_secrets_are_long() -> None:
    ring = SiteKeyRing(active="b", keys={"b": "2", "a": "1"})
    assert ring.dump() == '{"active": "b", "keys": {"a": "1", "b": "2"}}'
    generated = SiteKeyRing.generate(datetime(2026, 12, 25, tzinfo=UTC))
    assert len(generated.keys[generated.active]) == 43


def test_verify_rejects_malformed_and_unknown_tokens() -> None:
    ring = SiteKeyRing(active="a", keys={"a": "secret"})
    other = SiteKeyRing(active="b", keys={"b": "secret"})
    token = mint(ring, 1_800_000_000)
    head, body, sig = token.split(".")
    now = 1_800_000_001
    assert verify(token, ring, now)
    assert not verify(token, other, now)
    assert not verify(f"{head}.{body}", ring, now)
    assert not verify(f"{token}.x", ring, now)
    assert not verify(f"%%%.{body}.{sig}", ring, now)
    none_alg = b64url(json.dumps({"alg": "none", "kid": "a"}).encode())
    assert not verify(f"{none_alg}.{body}.{sig}", ring, now)
    no_kid = b64url(json.dumps({"alg": "HS256"}).encode())
    assert not verify(f"{no_kid}.{body}.{sig}", ring, now)
    for payload in ({"v": 1}, {"exp": "2100"}, {"exp": True}, [1]):
        encoded = b64url(json.dumps(payload).encode())
        assert not verify(f"{head}.{encoded}.{sig}", ring, now)
    not_dict = b64url(b"[1]")
    assert not verify(f"{not_dict}.{body}.{sig}", ring, now)


def test_kids_carry_their_creation_minute() -> None:
    at = datetime(2026, 12, 25, 18, 7, 42, tzinfo=UTC)
    kid = new_kid(at)
    assert kid.startswith("202612251807-") and len(kid) == 19
    assert kid_created_at(kid) == datetime(2026, 12, 25, 18, 7, tzinfo=UTC)
    assert kid_created_at("202612251807-x-y") == datetime(2026, 12, 25, 18, 7, tzinfo=UTC)
    assert kid_created_at("k1") is None and kid_created_at("notadate-x") is None
    assert created_before("k1", at) and created_before(kid, at)
    assert not created_before(kid, at - timedelta(minutes=1))


def test_rotate_keeps_old_kids_and_retire_drops_only_old_inactive_ones() -> None:
    start = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)
    ring = SiteKeyRing.generate(start)
    rotated = ring.rotated(start + timedelta(hours=1))
    assert rotated.active != ring.active and set(rotated.keys) == {ring.active, rotated.active}
    assert rotated.keys[ring.active] == ring.keys[ring.active]
    young = rotated.retired(start + timedelta(hours=12, minutes=59), timedelta(hours=13))
    assert young == rotated
    old = rotated.retired(start + timedelta(hours=14), timedelta(hours=13))
    assert set(old.keys) == {rotated.active}
    assert rotated.retired(start, timedelta(0)).keys.keys() == {rotated.active}


@pytest.mark.parametrize(
    ("text", "expected"),
    [("13h", timedelta(hours=13)), ("0s", timedelta(0)), ("30m", timedelta(minutes=30))],
)
def test_durations(text: str, expected: timedelta) -> None:
    assert parse_duration(text) == expected
    assert parse_duration("2d") == timedelta(days=2)


def test_bad_duration() -> None:
    with pytest.raises(Exception, match="duration"):
        parse_duration("13 hours")


class FakeSsm:
    def __init__(self, value: str) -> None:
        self.value, self.calls = value, []

    def get_parameter(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if self.value == "boom":
            raise RuntimeError("ssm unavailable")
        return {"Parameter": {"Value": self.value}}


def test_reloading_ring_refreshes_after_ttl_and_keeps_last_good() -> None:
    first = SiteKeyRing(active="a", keys={"a": "one"})
    second = SiteKeyRing(active="b", keys={"a": "one", "b": "two"})
    ssm, now = FakeSsm(second.dump()), [0.0]
    source = ReloadingKeyRing(first, ssm_loader(ssm, "/local-weather/prod/"), lambda: now[0], 300)
    now[0] = 299.0
    assert source() == first and ssm.calls == []
    now[0] = 300.0
    assert source() == second
    assert ssm.calls == [{"Name": "/local-weather/prod/SITE_SESSION_KEYS", "WithDecryption": True}]
    ssm.value, now[0] = "boom", 700.0
    assert source() == second
    ssm.value, now[0] = "not json", 1100.0
    assert source() == second and len(ssm.calls) == 3


def test_key_ring_source_per_environment() -> None:
    ephemeral = key_ring_source(Settings(_env_file=None))
    assert ephemeral() is ephemeral() and len(ephemeral().keys) == 1
    ring = SiteKeyRing(active="a", keys={"a": "one"})
    static = key_ring_source(Settings(_env_file=None, site_session_keys=ring.dump()))
    assert static() == ring
    ssm = FakeSsm(ring.dump())
    reloading = key_ring_source(
        Settings(
            _env_file=None,
            environment="test",
            site_session_keys=ring.dump(),
            ssm_parameter_prefix="/local-weather/prod",
        ),
        ssm_client=ssm,
    )
    assert isinstance(reloading, ReloadingKeyRing) and reloading() == ring
