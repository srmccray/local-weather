"""In-memory identity-service stand-in for BFF scenarios (identity_client.testing, no network).

The owner is ``owner@example.com``; the real owner address lives only in SSM/.env.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
from fastapi.testclient import TestClient
from identity_client.testing import LocalIssuer

from composition.app import create_app
from composition.site_keys import KeyRingSource
from core.settings import Settings

ISSUER = "https://auth.example.test"
OWNER = "owner@example.com"


class Identity:
    """JWKS plus ``/oauth/token`` minting for ``email``; refresh grants can be refused."""

    def __init__(self) -> None:
        self.issuer = LocalIssuer(issuer=ISSUER, audience="local-weather-web")
        self.email = OWNER
        self.grants: list[dict[str, list[str]]] = []
        self.refuse_refresh = False

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/.well-known/jwks.json":
            return httpx.Response(200, json=self.issuer.jwks())
        if request.url.path == "/oauth/token":
            form = parse_qs(request.content.decode())
            self.grants.append(form)
            if self.refuse_refresh and form.get("grant_type") == ["refresh_token"]:
                return httpx.Response(400, json={"error": "invalid_grant"})
            token = self.issuer.mint_token(sub="usr_owner", email=self.email, amr=("google",))
            return httpx.Response(200, json={"access_token": token, "refresh_token": "rt-1"})
        return httpx.Response(404)


def build_client(
    identity: Identity,
    tmp_path: Path,
    site_keys: KeyRingSource | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    **overrides: Any,
) -> TestClient:
    values: dict[str, Any] = {
        "identity_issuer": ISSUER,
        "public_base_url": "https://weather.example.test",
        "cookie_secure": True,
        "owner_emails": f" {OWNER.upper()} ",
        "database_url": f"sqlite+aiosqlite:///{tmp_path / 'auth.db'}",
        **overrides,
    }
    settings = Settings(_env_file=None, **values)
    app = create_app(
        settings,
        identity_transport=httpx.MockTransport(identity.handle),
        clock=clock,
        site_keys=site_keys,
    )
    return TestClient(app, base_url="https://testserver", follow_redirects=False)


def signed_in_client(settings: Settings, **create_kwargs: Any) -> TestClient:
    """A client signed in as the owner against ``settings`` (issuer and allow-list swapped in)."""
    identity = Identity()
    owner_settings = settings.model_copy(
        update={
            "identity_issuer": ISSUER,
            "owner_emails": OWNER,
            "public_base_url": "https://weather.example.test",
        }
    )
    app = create_app(
        owner_settings, identity_transport=httpx.MockTransport(identity.handle), **create_kwargs
    )
    client = TestClient(app, base_url="https://testserver", follow_redirects=False)
    assert sign_in(client).status_code == 302
    return client


def sign_in(client: TestClient, return_to: str = "/owner") -> httpx.Response:
    login = client.get("/api/v1/auth/login", params={"return_to": return_to})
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


def cookie_attrs(response: httpx.Response) -> dict[str, str]:
    """``name`` -> the full lower-cased ``Set-Cookie`` line (last one wins)."""
    return {c.split("=", 1)[0]: c.lower() for c in set_cookies(response)}


def is_cleared(line: str) -> bool:
    name, _, value = line.partition("=")
    return value.startswith(('""', ";")) or "max-age=0" in line.lower()
