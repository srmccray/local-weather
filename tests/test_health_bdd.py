"""US-0001 health frontdoor, exercised over HTTP through the public app factory."""

from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from composition.app import create_app
from core.settings import Settings

scenarios("health.feature")


@given(parsers.parse('the API is running with version "{version}"'), target_fixture="client")
def running_api(version: str) -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, app_version=version, environment="test")))


@when("a client calls GET /healthz", target_fixture="response")
def call_healthz(client: TestClient):
    return client.get("/healthz")


@then(parsers.parse('the response is 200 with status "{status}" and version "{version}"'))
def check_response(response, status: str, version: str) -> None:
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == status
    assert body["version"] == version
