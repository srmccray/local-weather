"""Stateless Cookie BFF OIDC routes (ADR-0015), ported from movie-ranking-v2.

The service is private: only accounts in ``OWNER_EMAILS`` get a session.
"""

from __future__ import annotations

import secrets
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Query, Request, Response, Security, status
from fastapi.responses import RedirectResponse
from fastapi.security import APIKeyCookie
from identity_client import (
    IdentityClientConfig,
    JWKSClient,
    JWTVerifier,
    Principal,
    TokenVerificationError,
    create_principal_dependency,
)
from pydantic import BaseModel

from composition import auth_session as s
from composition.site_keys import KeyRingSource
from composition.site_session import SITE_COOKIE, SITE_TTL_SECONDS, mint
from core.problems import ForbiddenProblem, UnauthorizedProblem
from core.settings import Settings

PREFIX = "/api/v1/auth"
SCOPES = "openid profile email offline_access"
#: Widened from ``/refresh`` so ``/resume`` can read it (ADR-0026); the old path is cleared.
REFRESH_PATH = PREFIX
LEGACY_REFRESH_PATH = f"{PREFIX}/refresh"
NO_STORE = {"Cache-Control": "no-store"}

PrincipalDep = Callable[..., Awaitable[Principal]]

#: Documents the owner requirement in OpenAPI; ``require_owner`` does the real check.
OWNER_SESSION = APIKeyCookie(
    name=s.ACCESS_COOKIE,
    scheme_name="ownerSession",
    description="identity-service access token for an OWNER_EMAILS account (ADR-0026).",
    auto_error=False,
)


class Me(BaseModel):
    sub: str
    email: str | None


def build_verifier(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> JWTVerifier:
    cfg = IdentityClientConfig(
        issuer=settings.identity_issuer,
        audience=settings.identity_client_id,
        jwks_url=settings.identity_jwks_url,
    )
    return JWTVerifier(cfg, jwks_client=JWKSClient(cfg, transport=transport))


def owner_dependency(settings: Settings, verifier: JWTVerifier) -> PrincipalDep:
    """401 without a valid session, 403 for a valid token that is not the owner's."""
    principal_dep = create_principal_dependency(
        verifier,
        cookie_name=s.ACCESS_COOKIE,
        csrf_cookie_name=s.CSRF_COOKIE,
        csrf_header_name=s.CSRF_HEADER,
    )

    async def require_owner(
        request: Request, _session: str | None = Security(OWNER_SESSION)
    ) -> Principal:
        principal = await principal_dep(request)
        if not s.is_owner(principal.email, settings.owners):
            raise ForbiddenProblem("This service is private to its owner.")
        return principal

    return require_owner


def callback_uri(settings: Settings) -> str:
    return f"{settings.public_base_url.rstrip('/')}{PREFIX}/callback"


def set_session(
    response: Response, settings: Settings, access: str, refresh: str | None, site_token: str
) -> None:
    """Access, refresh, CSRF and the edge's ``lw_site`` cookie (minted only for the owner)."""
    secure = settings.secure_cookies
    response.set_cookie(
        s.ACCESS_COOKIE, access, httponly=True, secure=secure, samesite="lax", path="/api"
    )
    if refresh:
        response.set_cookie(
            s.REFRESH_COOKIE,
            refresh,
            httponly=True,
            secure=secure,
            samesite="lax",
            path=REFRESH_PATH,
        )
    response.set_cookie(
        SITE_COOKIE,
        site_token,
        max_age=SITE_TTL_SECONDS,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        s.CSRF_COOKIE,
        secrets.token_urlsafe(24),
        httponly=False,
        secure=secure,
        samesite="lax",
        path="/",
    )


def clear_session(response: Response, settings: Settings) -> None:
    secure = settings.secure_cookies
    response.delete_cookie(s.ACCESS_COOKIE, path="/api", secure=secure)
    response.delete_cookie(s.REFRESH_COOKIE, path=REFRESH_PATH, secure=secure)
    response.delete_cookie(s.REFRESH_COOKIE, path=LEGACY_REFRESH_PATH, secure=secure)
    response.delete_cookie(SITE_COOKIE, path="/", secure=secure)
    response.delete_cookie(s.CSRF_COOKIE, path="/", secure=secure)


def require_csrf(request: Request) -> None:
    if not s.csrf_matches(request.cookies.get(s.CSRF_COOKIE), request.headers.get(s.CSRF_HEADER)):
        raise ForbiddenProblem("CSRF token missing or invalid.")


async def exchange(
    settings: Settings, transport: httpx.AsyncBaseTransport | None, data: dict[str, str]
) -> tuple[str, str]:
    async with httpx.AsyncClient(
        base_url=settings.identity_issuer.rstrip("/"), transport=transport, timeout=10.0
    ) as client:
        response = await client.post("/oauth/token", data=data)
    if response.status_code != 200:
        raise UnauthorizedProblem(f"Identity token exchange failed ({response.status_code}).")
    payload = response.json()
    return str(payload.get("access_token", "")), str(payload.get("refresh_token", ""))


def build_auth_router(
    settings: Settings,
    verifier: JWTVerifier,
    require_owner: PrincipalDep,
    site_keys: KeyRingSource,
    transport: httpx.AsyncBaseTransport | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> APIRouter:
    router = APIRouter(prefix=PREFIX, tags=["auth"])
    key = settings.state_signing_key

    def start_session(response: Response, access: str, refresh: str | None) -> None:
        site_token = mint(site_keys(), int(clock().timestamp()))
        set_session(response, settings, access, refresh, site_token)

    async def refreshed(token: str) -> tuple[str, str]:
        """Exchange a refresh token and re-check the allow-list; 401 or 403 on failure."""
        grant = {
            "grant_type": "refresh_token",
            "client_id": settings.identity_client_id,
            "refresh_token": token,
        }
        access, rotated = await exchange(settings, transport, grant)
        await verified_owner(access)
        return access, rotated

    async def verified_owner(access: str) -> Principal:
        try:
            principal = await verifier.verify_token(access)
        except TokenVerificationError as exc:
            raise UnauthorizedProblem(f"Invalid access token: {exc}") from exc
        if not s.is_owner(principal.email, settings.owners):
            holder = Response()
            clear_session(holder, settings)
            raise ForbiddenProblem("This service is private to its owner.", holder.raw_headers)
        return principal

    @router.get("/login")
    async def login(return_to: str = Query(default="/")) -> RedirectResponse:
        verifier_code, challenge = s.generate_pkce_pair()
        state = secrets.token_urlsafe(24)
        signed = s.encode_signed_state(
            key,
            state=state,
            code_verifier=verifier_code,
            return_to=return_to,
            now_ts=int(time.time()),
        )
        query = {
            "response_type": "code",
            "client_id": settings.identity_client_id,
            "redirect_uri": callback_uri(settings),
            "scope": SCOPES,
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
        if settings.identity_idp_hint:
            query["idp_hint"] = settings.identity_idp_hint
        target = f"{settings.identity_issuer.rstrip('/')}/oauth/authorize?{urlencode(query)}"
        response = RedirectResponse(target, status_code=status.HTTP_302_FOUND)
        response.set_cookie(
            s.STATE_COOKIE,
            signed,
            max_age=s.STATE_TTL_SECONDS,
            httponly=True,
            secure=settings.secure_cookies,
            samesite="lax",
            path=PREFIX,
        )
        return response

    @router.get("/callback")
    async def callback(request: Request, code: str, state: str) -> RedirectResponse:
        try:
            data = s.decode_signed_state(
                key, request.cookies.get(s.STATE_COOKIE, ""), now_ts=int(time.time())
            )
        except ValueError as exc:
            raise UnauthorizedProblem(str(exc)) from exc
        if not secrets.compare_digest(data["state"], state):
            raise UnauthorizedProblem("OIDC state mismatch.")
        access, refresh = await exchange(
            settings,
            transport,
            {
                "grant_type": "authorization_code",
                "client_id": settings.identity_client_id,
                "code": code,
                "redirect_uri": callback_uri(settings),
                "code_verifier": data["code_verifier"],
            },
        )
        await verified_owner(access)
        response = RedirectResponse(data["return_to"], status_code=status.HTTP_302_FOUND)
        response.delete_cookie(s.STATE_COOKIE, path=PREFIX, secure=settings.secure_cookies)
        start_session(response, access, refresh or None)
        return response

    @router.get("/resume")
    async def resume(request: Request, return_to: str = Query(default="/")) -> RedirectResponse:
        """Silent re-entry from the edge gate: refresh if possible, else start sign-in."""
        target = s.sanitize_return_to(return_to)
        token = request.cookies.get(s.REFRESH_COOKIE, "")
        if token:
            try:
                access, rotated = await refreshed(token)
            except UnauthorizedProblem:
                pass
            else:
                response = RedirectResponse(target, status.HTTP_302_FOUND, headers=NO_STORE)
                start_session(response, access, rotated or None)
                return response
        login_url = f"{PREFIX}/login?{urlencode({'return_to': target})}"
        response = RedirectResponse(login_url, status.HTTP_302_FOUND, headers=NO_STORE)
        clear_session(response, settings)
        return response

    @router.post("/refresh", status_code=status.HTTP_204_NO_CONTENT)
    async def refresh(request: Request) -> Response:
        require_csrf(request)
        token = request.cookies.get(s.REFRESH_COOKIE, "")
        if not token:
            raise UnauthorizedProblem("Missing refresh cookie.")
        try:
            access, rotated = await refreshed(token)
        except UnauthorizedProblem as exc:
            holder = Response()
            clear_session(holder, settings)
            raise UnauthorizedProblem("Refresh session rejected.", holder.raw_headers) from exc
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        start_session(response, access, rotated or None)
        return response

    @router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
    async def logout(request: Request) -> Response:
        require_csrf(request)
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        clear_session(response, settings)
        return response

    @router.get("/me", response_model=Me)
    async def me(principal: Principal = Depends(require_owner)) -> Me:
        return Me(sub=principal.sub, email=principal.email)

    return router
