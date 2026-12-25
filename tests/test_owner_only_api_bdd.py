"""US-0039 scenarios: the API enforces the owner itself, behind or around the edge."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pytest_bdd import given as bdd_given
from pytest_bdd import scenarios, then, when

from tests.identity_sandbox import Identity, build_client, sign_in

LANDMARK = (47.6205063, -122.3492774, 158.0)
PUBLIC_OPERATIONS = {
    ("get", "/healthz"),
    ("get", "/api/v1/auth/login"),
    ("get", "/api/v1/auth/callback"),
    ("get", "/api/v1/auth/resume"),
    ("post", "/api/v1/auth/refresh"),
    ("post", "/api/v1/auth/logout"),
}
DATA_ROUTES = [
    ("/api/v1/observations", {"station": "K0S9"}),
    ("/api/v1/location", {}),
    ("/api/v1/freshness", {}),
]

scenarios("owner_only_api.feature")


@pytest.fixture
def ctx() -> dict[str, Any]:
    return {}


@bdd_given("no session cookies and an app whose database cannot be reached")
def unreachable(ctx: dict[str, Any], tmp_path: Path) -> None:
    url = f"sqlite+aiosqlite:///{tmp_path / 'missing' / 'dir' / 'x.db'}"
    ctx["client"] = build_client(Identity(), tmp_path, database_url=url)


@bdd_given("no session cookies and a working database")
def working(ctx: dict[str, Any], tmp_path: Path, database_url: str) -> None:
    ctx["client"] = build_client(Identity(), tmp_path, database_url=database_url)


@bdd_given("a valid access token for an account that is not in OWNER_EMAILS")
def stranger(ctx: dict[str, Any], tmp_path: Path) -> None:
    identity = Identity()
    client = build_client(identity, tmp_path)
    token = identity.issuer.mint_token(sub="usr_x", email="someone.else@example.com")
    client.cookies.set("lw_access_token", token)
    ctx["client"] = client


@bdd_given("a signed-in owner and precise home coordinates configured")
def owner(ctx: dict[str, Any], tmp_path: Path) -> None:
    lat, lon, elevation = LANDMARK
    client = build_client(
        Identity(), tmp_path, home_lat=lat, home_lon=lon, home_elevation_m=elevation
    )
    assert sign_in(client).status_code == 302
    ctx["client"] = client


@when("the observations, location and freshness routes are called")
def call_all(ctx: dict[str, Any]) -> None:
    ctx["responses"] = [ctx["client"].get(path, params=q) for path, q in DATA_ROUTES]


@when("the observations route is called")
def call_observations(ctx: dict[str, Any]) -> None:
    ctx["responses"] = [ctx["client"].get(*DATA_ROUTES[0][:1], params=DATA_ROUTES[0][1])]


@when("the location route is called")
def call_location(ctx: dict[str, Any]) -> None:
    ctx["responses"] = [ctx["client"].get("/api/v1/location")]


@when("GET /healthz and GET /healthz?check_db=true are called")
def call_health(ctx: dict[str, Any]) -> None:
    client = ctx["client"]
    ctx["responses"] = [client.get("/healthz"), client.get("/healthz?check_db=true")]


def problems(ctx: dict[str, Any], status: int) -> None:
    for response in ctx["responses"]:
        assert response.status_code == status, response.text
        assert response.headers["content-type"].startswith("application/problem+json")
        assert "latitude" not in response.text


@then("each answers 401 Problem Details")
def check_401(ctx: dict[str, Any]) -> None:
    assert len(ctx["responses"]) == 3
    problems(ctx, 401)


@then("it answers 403 Problem Details")
def check_403(ctx: dict[str, Any]) -> None:
    problems(ctx, 403)


@then("it returns the configured coordinates with precision exact")
def check_exact(ctx: dict[str, Any]) -> None:
    [response] = ctx["responses"]
    assert response.status_code == 200
    assert response.json() == {
        "label": "Greenbank, WA",
        "latitude": LANDMARK[0],
        "longitude": LANDMARK[1],
        "precision": "exact",
        "elevation_m": LANDMARK[2],
    }


@then("both answer 200")
def check_health(ctx: dict[str, Any]) -> None:
    plain, checked = ctx["responses"]
    assert plain.status_code == 200 and checked.status_code == 200
    assert checked.json()["db"] == "ok"


@pytest.fixture(scope="module")
def schema(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    client = build_client(Identity(), tmp_path_factory.mktemp("openapi"))
    return dict(client.app.openapi())


def test_every_operation_but_sign_in_and_health_declares_the_owner(
    schema: dict[str, Any],
) -> None:
    operations = [
        (method, path, op) for path, item in schema["paths"].items() for method, op in item.items()
    ]
    assert {(m, p) for m, p, _ in operations} >= PUBLIC_OPERATIONS
    assert "ownerSession" in schema["components"]["securitySchemes"]

    @settings(max_examples=len(operations))
    @given(st.sampled_from(operations))
    def check(operation: tuple[str, str, dict[str, Any]]) -> None:
        method, path, op = operation
        owner = {"ownerSession": []} in op.get("security", [])
        assert owner == ((method, path) not in PUBLIC_OPERATIONS), (method, path)

    check()
