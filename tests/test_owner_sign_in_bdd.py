"""US-0007 scenarios: the BFF against an in-memory identity issuer (identity_client.testing).

The owner is ``owner@example.com``; the real owner address lives only in SSM/.env.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from pytest_bdd import given, scenarios, then, when

from tests.identity_sandbox import OWNER, Identity, build_client, set_cookies, sign_in

LANDMARK = (47.6205063, -122.3492774, 158.0)

scenarios("owner_sign_in.feature")


@pytest.fixture
def identity() -> Identity:
    return Identity()


@pytest.fixture
def client(identity: Identity, tmp_path: Path) -> TestClient:
    return build_client(
        identity,
        tmp_path,
        home_lat=LANDMARK[0],
        home_lon=LANDMARK[1],
        home_elevation_m=LANDMARK[2],
    )


@given("the identity sandbox seeded with local-weather-web", target_fixture="ctx")
@given("OWNER_EMAILS lists only the owner", target_fixture="ctx")
def sandbox(client: TestClient, identity: Identity) -> dict[str, Any]:
    return {"client": client, "identity": identity}


@given("a signed-in owner session", target_fixture="ctx")
@given("a signed-in session", target_fixture="ctx")
def signed_in(client: TestClient, identity: Identity) -> dict[str, Any]:
    assert sign_in(client).status_code == 302
    return {"client": client, "identity": identity}


@when("the owner completes /api/v1/auth/login -> callback")
def owner_flow(ctx: dict[str, Any]) -> None:
    ctx["callback"] = sign_in(ctx["client"])


ME_STEP = (
    "GET /api/v1/auth/me returns the owner's sub and "
    "session cookies are HttpOnly; Secure; SameSite=Lax"
)


@then(ME_STEP)
def check_me(ctx: dict[str, Any]) -> None:
    callback = ctx["callback"]
    assert callback.status_code == 302 and callback.headers["location"] == "/owner"
    grant = ctx["identity"].grants[0]
    assert grant["grant_type"] == ["authorization_code"] and grant["code_verifier"][0]
    cookies = {c.split("=", 1)[0]: c.lower() for c in set_cookies(callback)}
    for name in ("lw_access_token", "lw_refresh_token"):
        assert "httponly" in cookies[name] and "secure" in cookies[name]
        assert "samesite=lax" in cookies[name]
    assert "secure" in cookies["csrf_token"] and "httponly" not in cookies["csrf_token"]
    me = ctx["client"].get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json() == {"sub": "usr_owner", "email": OWNER}


@when("calling GET /api/v1/location?precision=exact", target_fixture="exact")
def exact_location(ctx: dict[str, Any]) -> httpx.Response:
    return ctx["client"].get("/api/v1/location", params={"precision": "exact"})


@then("the full configured coordinates are returned")
def check_exact(exact: httpx.Response) -> None:
    assert exact.status_code == 200
    assert exact.json() == {
        "label": "Greenbank, WA",
        "latitude": LANDMARK[0],
        "longitude": LANDMARK[1],
        "precision": "exact",
        "elevation_m": LANDMARK[2],
    }


@then("an anonymous call with precision=exact answers 401")
def check_anonymous(client: TestClient) -> None:
    client.cookies.clear()
    response = client.get("/api/v1/location", params={"precision": "exact"})
    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert "47.62" not in response.text
    assert client.get("/api/v1/location").json()["latitude"] == 47.62


@when("a different verified Google account completes the callback")
def stranger(ctx: dict[str, Any]) -> None:
    ctx["identity"].email = "someone.else@example.com"
    ctx["callback"] = sign_in(ctx["client"])


@then("the API answers 403 as RFC 7807 Problem Details and sets no session cookies")
def check_refused(ctx: dict[str, Any]) -> None:
    callback = ctx["callback"]
    assert callback.status_code == 403
    problem = callback.json()
    assert problem["status"] == 403 and problem["title"] == "Forbidden"
    assert callback.headers["content-type"].startswith("application/problem+json")
    for cookie in set_cookies(callback):
        name, _, value = cookie.partition("=")
        assert value.startswith(('""', ";")) or "max-age=0" in cookie.lower(), cookie
    assert ctx["client"].get("/api/v1/auth/me").status_code == 401


@when("a POST arrives without X-CSRF-Token", target_fixture="posted")
def post_without_csrf(ctx: dict[str, Any]) -> httpx.Response:
    return ctx["client"].post("/api/v1/auth/logout")


@then("the API answers 403 as RFC 7807 Problem Details")
def check_csrf(posted: httpx.Response, ctx: dict[str, Any]) -> None:
    assert posted.status_code == 403
    assert posted.json()["detail"] == "CSRF token missing or invalid."
    assert posted.headers["content-type"].startswith("application/problem+json")
    csrf = ctx["client"].cookies.get("csrf_token")
    assert (
        ctx["client"].post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 204
    )
