"""TASK-0006 scenarios through the public Lambda entrypoint (``lambda_handler.handler``)."""

from __future__ import annotations

import importlib
import json
from types import ModuleType
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("lambda_entrypoint.feature")


def http_event(path: str, query: str = "") -> dict[str, Any]:
    """Minimal API Gateway HTTP API (payload v2) event, as CloudFront forwards it."""
    return {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": path,
        "rawQueryString": query,
        "headers": {"host": "weather.example.test", "accept": "application/json"},
        "requestContext": {
            "http": {
                "method": "GET",
                "path": path,
                "protocol": "HTTP/1.1",
                "sourceIp": "203.0.113.9",
            },
            "domainName": "weather.example.test",
            "stage": "$default",
        },
        "isBase64Encoded": False,
    }


def load_handler(monkeypatch: pytest.MonkeyPatch, database_url: str) -> ModuleType:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("PROVIDER_MODE", "fixtures")
    monkeypatch.setenv(
        "ARCHIVE_URL", f"file://{database_url.rsplit('/', 1)[0].split(':///')[-1]}/archive"
    )
    monkeypatch.setenv("ENVIRONMENT", "test")
    # A local .env may hold the real AirNow key; the handler runs keyless here (TASK-0015).
    monkeypatch.setenv("AIRNOW_API_KEY", "")
    monkeypatch.delenv("SSM_PARAMETER_PREFIX", raising=False)
    from composition.runtime_config import get_settings

    get_settings.cache_clear()
    import lambda_handler

    return importlib.reload(lambda_handler)


@given("the Lambda handler loaded with a migrated database", target_fixture="module")
def migrated(monkeypatch: pytest.MonkeyPatch, database_url: str) -> ModuleType:
    return load_handler(monkeypatch, database_url)


@given("the Lambda handler loaded with an unreachable database", target_fixture="module")
def unreachable(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> ModuleType:
    return load_handler(monkeypatch, f"sqlite+aiosqlite:///{tmp_path / 'missing' / 'no.db'}")


def call(module: ModuleType, path: str, query: str = "") -> tuple[int, dict[str, Any]]:
    response = module.handler(http_event(path, query), None)
    return int(response["statusCode"]), json.loads(response["body"])


@when("API Gateway sends GET /healthz and GET /healthz?check_db=true", target_fixture="probes")
def both_probes(module: ModuleType) -> list[tuple[int, dict[str, Any]]]:
    return [call(module, "/healthz"), call(module, "/healthz", "check_db=true")]


@then('the plain probe omits db and the checked probe reports db "ok"')
def check_probes(probes: list[tuple[int, dict[str, Any]]]) -> None:
    (plain_status, plain), (checked_status, checked) = probes
    assert plain_status == 200 and plain["status"] == "ok" and "db" not in plain
    assert plain["environment"] == "test" and plain["database"] == "sqlite"
    assert checked_status == 200 and checked["status"] == "ok" and checked["db"] == "ok"


@when("API Gateway sends GET /healthz?check_db=true", target_fixture="probe")
def checked_probe(module: ModuleType) -> tuple[int, dict[str, Any]]:
    return call(module, "/healthz", "check_db=true")


@then(parsers.parse('the API answers 503 with db "error"'))
def check_unhealthy(probe: tuple[int, dict[str, Any]]) -> None:
    status, body = probe
    assert status == 503 and body["db"] == "error" and body["status"] == "degraded"


@when('the scheduler invokes {"job": "heartbeat"} and {"job": "nope"}', target_fixture="jobs")
def scheduled(module: ModuleType) -> dict[str, Any]:
    outcome: dict[str, Any] = {"heartbeat": module.handler({"job": "heartbeat"}, None)}
    with pytest.raises(LookupError, match="unknown job 'nope'") as excinfo:
        module.handler({"job": "nope"}, None)
    outcome["nope"] = str(excinfo.value)
    return outcome


@then("heartbeat answers ok and the unregistered job fails loudly")
def check_jobs(jobs: dict[str, Any]) -> None:
    assert jobs["heartbeat"] == {"job": "heartbeat", "status": "ok", "version": "0.1.0"}
    assert (
        "registered: ['alerts', 'backfill', 'collect', 'heartbeat', 'nowcast', 'prune', 'verify']"
        in jobs["nope"]
    )


@when('the scheduler invokes {"job": "collect"}', target_fixture="collected")
def collect_job(module: ModuleType) -> dict[str, Any]:
    return dict(module.handler({"job": "collect"}, None))


@then("the job reports every source ok with rows inserted")
def check_collect(collected: dict[str, Any]) -> None:
    assert collected["job"] == "collect" and collected["status"] == "ok", collected
    by_source = {s["source"]: s for s in collected["sources"]}
    observations = by_source["nws-observations"]
    assert by_source["nws-forecast"]["status"] == "ok" and by_source["nws-forecast"]["inserted"] > 0
    assert observations["source"] == "nws-observations" and observations["status"] == "ok"
    assert observations["inserted"] > 0 and observations["failed_stations"] == []


@when(
    'the scheduler invokes {"job": "collect"} and API Gateway then sends GET /healthz and '
    "GET /healthz?check_db=true",
    target_fixture="after_job",
)
def job_then_http(module: ModuleType) -> list[tuple[int, Any]]:
    module.handler({"job": "collect"}, None)
    return [call(module, "/healthz"), call(module, "/healthz", "check_db=true")]


@then("both HTTP requests answer 200")
def check_after_job(after_job: list[tuple[int, Any]]) -> None:
    assert [status for status, _ in after_job] == [200, 200], after_job
    assert after_job[1][1]["db"] == "ok"
