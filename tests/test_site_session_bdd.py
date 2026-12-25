"""US-0038 scenarios: the lw_site cookie, silent resume and key rotation (TASK-0038)."""

from __future__ import annotations

import io
import json
from contextlib import redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from composition.site_session import SITE_COOKIE, SiteKeyRing, b64url_decode, mint, verify
from scripts.rotate_site_key import run
from tests.identity_sandbox import Identity, build_client, cookie_attrs, is_cleared, sign_in

scenarios("site_session.feature")

START = datetime(2026, 12, 25, 18, 0, tzinfo=UTC)


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def ctx(tmp_path: Path) -> dict[str, Any]:
    identity, clock = Identity(), Clock()
    ring = SiteKeyRing(active="k1", keys={"k1": "site-secret-one"})
    client = build_client(identity, tmp_path, site_keys=lambda: ring, clock=clock)
    return {"client": client, "identity": identity, "clock": clock, "ring": ring}


def site_value(response: httpx.Response) -> str:
    line = next(c for c in response.headers.get_list("set-cookie") if c.startswith(SITE_COOKIE))
    return line.split(";", 1)[0].split("=", 1)[1]


def exp_of(token: str) -> int:
    return int(json.loads(b64url_decode(token.split(".")[1]))["exp"])


@given("the identity sandbox with an owner")
@given("a browser with no cookies")
def sandbox(ctx: dict[str, Any]) -> None:
    ctx["client"].cookies.clear()


@given("a signed-in owner")
def signed_in(ctx: dict[str, Any]) -> None:
    ctx["signed_in"] = sign_in(ctx["client"])
    assert ctx["signed_in"].status_code == 302


@given("a signed-in owner whose site cookie was minted an hour ago")
def signed_in_an_hour_ago(ctx: dict[str, Any]) -> None:
    signed_in(ctx)
    ctx["clock"].now = START + timedelta(hours=1)


@given("a signed-in owner whose site cookie has expired")
def signed_in_expired(ctx: dict[str, Any]) -> None:
    signed_in(ctx)
    ctx["clock"].now = START + timedelta(hours=13)
    assert not verify(site_value(ctx["signed_in"]), ctx["ring"], ctx["clock"].now.timestamp())


@given("a signed-in owner whose refresh token identity-service refuses")
def signed_in_refused(ctx: dict[str, Any]) -> None:
    signed_in(ctx)
    ctx["identity"].refuse_refresh = True


@when("the owner completes login and callback")
def owner_flow(ctx: dict[str, Any]) -> None:
    ctx["response"] = sign_in(ctx["client"])


@when("a different verified account completes login and callback")
def stranger_flow(ctx: dict[str, Any]) -> None:
    ctx["identity"].email = "someone.else@example.com"
    ctx["response"] = sign_in(ctx["client"])


@when("the SPA refreshes with a valid CSRF header")
def refresh(ctx: dict[str, Any]) -> None:
    client = ctx["client"]
    csrf = client.cookies.get("csrf_token")
    ctx["response"] = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})


@when("the owner signs out")
def sign_out(ctx: dict[str, Any]) -> None:
    client = ctx["client"]
    csrf = client.cookies.get("csrf_token")
    ctx["response"] = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})


@when(parsers.parse("the browser follows the edge redirect to resume with return_to {target}"))
def resume(ctx: dict[str, Any], target: str) -> None:
    ctx["grants_before"] = len(ctx["identity"].grants)
    ctx["response"] = ctx["client"].get("/api/v1/auth/resume", params={"return_to": target})


@then("the response sets lw_site for the edge, valid with the active key for at most 12 hours")
def check_sign_in_cookie(ctx: dict[str, Any]) -> None:
    response = ctx["response"]
    assert response.status_code == 302
    line = cookie_attrs(response)[SITE_COOKIE]
    for attr in ("path=/;", "httponly", "secure", "samesite=lax", "max-age=43200"):
        assert attr in line, line
    token, now = site_value(response), START.timestamp()
    assert verify(token, ctx["ring"], now)
    assert exp_of(token) <= now + 12 * 3600 and not verify(token, ctx["ring"], now + 12 * 3600)


@then("a new lw_site with a later exp is set alongside a new access token")
def check_refresh(ctx: dict[str, Any]) -> None:
    response, first = ctx["response"], site_value(ctx["signed_in"])
    assert response.status_code == 204
    attrs = cookie_attrs(response)
    assert "lw_access_token" in attrs
    assert exp_of(site_value(response)) == exp_of(first) + 3600


@then("lw_site, the access, both refresh paths and the CSRF cookies are cleared")
def check_logout(ctx: dict[str, Any]) -> None:
    response = ctx["response"]
    assert response.status_code == 204
    lines = response.headers.get_list("set-cookie")
    cleared = {(line.split("=", 1)[0], path_of(line)) for line in lines if is_cleared(line)}
    assert cleared >= {
        (SITE_COOKIE, "/"),
        ("lw_access_token", "/api"),
        ("lw_refresh_token", "/api/v1/auth"),
        ("lw_refresh_token", "/api/v1/auth/refresh"),
        ("csrf_token", "/"),
    }


def path_of(line: str) -> str:
    for part in line.split(";"):
        key, _, value = part.strip().partition("=")
        if key.lower() == "path":
            return value
    return ""


@then(
    "a fresh lw_site and access cookie are set and it redirects to /history using the refresh grant"
)
def check_resume(ctx: dict[str, Any]) -> None:
    response = ctx["response"]
    assert response.status_code == 302 and response.headers["location"] == "/history"
    assert response.headers["cache-control"] == "no-store"
    assert verify(site_value(response), ctx["ring"], ctx["clock"].now.timestamp())
    assert "lw_access_token" in cookie_attrs(response)
    new_grants = ctx["identity"].grants[ctx["grants_before"] :]
    assert [g["grant_type"] for g in new_grants] == [["refresh_token"]]


@then("it is redirected to /api/v1/auth/login?return_to=%2Fhistory")
def check_login_fallback(ctx: dict[str, Any]) -> None:
    response = ctx["response"]
    assert response.status_code == 302
    assert response.headers["location"] == "/api/v1/auth/login?return_to=%2Fhistory"
    assert SITE_COOKIE not in {k for k, v in cookie_attrs(response).items() if not is_cleared(v)}


@then("it is redirected to /api/v1/auth/login?return_to=%2Fhistory and the session is cleared")
def check_refused_fallback(ctx: dict[str, Any]) -> None:
    check_login_fallback(ctx)
    lines = ctx["response"].headers.get_list("set-cookie")
    assert any(line.startswith(SITE_COOKIE) and is_cleared(line) for line in lines)


@then("it is redirected to /")
def check_off_site(ctx: dict[str, Any]) -> None:
    assert ctx["response"].status_code == 302 and ctx["response"].headers["location"] == "/"


@then("the response is 403 Problem Details and sets no lw_site cookie")
def check_stranger(ctx: dict[str, Any]) -> None:
    response = ctx["response"]
    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/problem+json")
    for line in response.headers.get_list("set-cookie"):
        assert not line.startswith(SITE_COOKIE) or is_cleared(line), line


class FakeStore:
    def __init__(self, ring: SiteKeyRing | None) -> None:
        self.ring = ring

    def read(self) -> SiteKeyRing | None:
        return self.ring

    def write(self, ring: SiteKeyRing) -> None:
        self.ring = ring


class FakeEdge:
    def __init__(self) -> None:
        self.keys: dict[str, str] = {}

    def kids(self) -> set[str]:
        return set(self.keys)

    def put(self, kid: str, secret: str) -> None:
        self.keys[kid] = secret

    def delete(self, kid: str) -> None:
        del self.keys[kid]


@given("a key ring with one active kid in fake SSM and edge stores")
def rotation_stores(ctx: dict[str, Any]) -> None:
    store, edge = FakeStore(None), FakeEdge()
    ctx["store"], ctx["edge"], ctx["out"] = store, edge, io.StringIO()
    with redirect_stdout(ctx["out"]):
        assert run("init", store, lambda: edge, START, timedelta(hours=13)) == 0
        assert run("init", store, lambda: edge, START, timedelta(hours=13)) == 1
        assert run("sync", store, lambda: edge, START, timedelta(hours=13)) == 0
    assert store.ring is not None and edge.keys == store.ring.keys


@when("rotate and then retire with no grace period run")
def rotate_then_retire(ctx: dict[str, Any]) -> None:
    store, edge = ctx["store"], ctx["edge"]
    ctx["old"] = store.ring
    ctx["old_token"] = mint(store.ring, int(START.timestamp()))
    later = START + timedelta(minutes=5)
    with redirect_stdout(ctx["out"]):
        assert run("rotate", store, lambda: edge, later, timedelta(hours=13)) == 0
        ctx["rotated"] = SiteKeyRing(active=store.ring.active, keys=dict(edge.keys))
        ctx["new_token"] = mint(store.ring, int(later.timestamp()))
        assert run("retire", store, lambda: edge, later, timedelta(0)) == 0
        assert run("status", store, lambda: edge, later, timedelta(0)) == 0
    ctx["retired"] = SiteKeyRing(active=store.ring.active, keys=dict(edge.keys))


@then(
    "a cookie from the old kid verifies after rotate but not after retire, the new kid "
    "verifies throughout, and no secret is printed"
)
def check_rotation(ctx: dict[str, Any]) -> None:
    now = START.timestamp() + 600
    assert verify(ctx["old_token"], ctx["rotated"], now)
    assert not verify(ctx["old_token"], ctx["retired"], now)
    assert verify(ctx["new_token"], ctx["rotated"], now)
    assert verify(ctx["new_token"], ctx["retired"], now)
    assert ctx["store"].ring.keys == ctx["edge"].keys and len(ctx["edge"].keys) == 1
    printed = ctx["out"].getvalue()
    for secret in [*ctx["old"].keys.values(), *ctx["rotated"].keys.values()]:
        assert secret not in printed
