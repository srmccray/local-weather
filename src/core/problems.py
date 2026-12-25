"""RFC 7807 Problem Details for every error response."""

from __future__ import annotations

from collections.abc import Sequence

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

PROBLEM_JSON = "application/problem+json"


class ProblemException(Exception):
    status_code = 400
    title = "Bad Request"

    def __init__(self, detail: str, raw_headers: Sequence[tuple[bytes, bytes]] = ()) -> None:
        super().__init__(detail)
        self.detail = detail
        self.raw_headers = list(raw_headers)


class UnauthorizedProblem(ProblemException):
    status_code = 401
    title = "Unauthorized"


class ForbiddenProblem(ProblemException):
    status_code = 403
    title = "Forbidden"


def problem_response(
    status: int, title: str, detail: str, instance: str, headers: dict[str, str] | None = None
) -> JSONResponse:
    body = {
        "type": f"https://httpstatuses.com/{status}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": instance,
    }
    return JSONResponse(body, status_code=status, media_type=PROBLEM_JSON, headers=headers)


def register_problem_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemException)
    async def _problem(request: Request, exc: ProblemException) -> JSONResponse:
        response = problem_response(exc.status_code, exc.title, exc.detail, request.url.path)
        response.raw_headers.extend(h for h in exc.raw_headers if h[0].lower() == b"set-cookie")
        return response

    @app.exception_handler(HTTPException)
    async def _http(request: Request, exc: HTTPException) -> JSONResponse:
        title = {401: "Unauthorized", 403: "Forbidden", 404: "Not Found"}.get(
            exc.status_code, "Error"
        )
        return problem_response(
            exc.status_code, title, str(exc.detail), request.url.path, dict(exc.headers or {})
        )
