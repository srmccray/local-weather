"""US-0007 scenarios: the BFF against an in-memory identity issuer (identity_client.testing).

The owner is ``owner@example.com``; the real owner address lives only in SSM/.env.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient
from identity_client.testing import LocalIssuer
from pytest_bdd import given, scenarios, then, when

from composition.app import create_app
from core.settings import Settings

ISSUER = "https://auth.example.test"
OWNER = "owner@example.com"
LANDMARK = (47.6205063, -122.3492774, 158.0)

scenarios("owner_sign_in.feature")


class Identity:
    """Stand-in for identity-service: JWKS plus /oauth/token minting for ``email``."""

    def __init__(self) -> None:
        self.issuer = LocalIssuer(issuer=ISSUER, audience="local-weather-web")
        self.email = OWNER
        self.grants: list[dict[str, list[str]]] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/.well-known/jwks.json":
            return httpx.Response(200, json=self.issuer.jwks())
        if request.url.path == "/oauth/token":
            form = parse_qs(request.content.decode())
            self.grants.append(form)
            token = self.issuer.mint_token(sub="usr_owner", email=self.email, amr=("google",))
            return httpx.Response(200, json={"access_token": token, "refresh_token": "rt-1"})
        return httpx.Response(404)


@pytest.fixture
def identity() -> Identity:
    return Identity()


@pytest.fixture
def client(identity: Identity, tmp_path: Any) -> TestClient:
    settings = Settings(
        _env_file=None,
        identity_issuer=ISSUER,
        public_base_url="https://weather.example.test",
        cookie_secure=True,
        owner_emails=f" {OWNER.upper()} ",
        home_lat=LANDMARK[0],
        home_lon=LANDMARK[1],
        home_elevation_m=LANDMARK[2],
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'auth.db'}",
    )
    app = create_app(settings, identity_transport=httpx.MockTransport(identity.handle))
    return TestClient(app, base_url="https://testserver", follow_redirects=False)


def sign_in(client: TestClient) -> httpx.Response:
    login = client.get("/api/v1/auth/login", params={"return_to": "/owner"})
    assert login.status_code == 302
    target = urlsplit(login.headers["location"])
    query = parse_qs(target.query)
    assert target.path == "/oauth/authorize"
    assert query["client_id"] == ["local-weather-web"]
    assert query["code_challenge_method"] == ["S256"] and query["idp_hint"] == ["google"]
    assert query["redirect_uri"] == ["https://weather.example.test/api/v1/auth/callback"]
    return client.get("/api/v1/auth/callback", params={"code": "c-1", "state": query["state"][0]})


def set_cookies(response: httpx.Response) -> list[str]:
    return response.headers.get_list("set-cookie")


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
