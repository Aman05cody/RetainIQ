import re

from fastapi.testclient import TestClient

from retainiq.core.config import Settings
from retainiq.main import create_app


def test_health_has_live_environment_and_request_id():
    with TestClient(create_app(Settings(_env_file=None, app_env="test"))) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "retainiq-api",
        "environment": "test",
    }
    assert re.fullmatch(r"[a-f0-9]{32}", response.headers["X-Request-ID"])


def test_version_and_openapi_share_configured_version():
    app = create_app(Settings(_env_file=None, app_version="0.1.2"))
    with TestClient(app) as client:
        response = client.get("/api/v1/version")
        schema = client.get("/openapi.json").json()

    assert response.status_code == 200
    assert response.json() == {
        "service": "retainiq-api",
        "version": "0.1.2",
        "api_version": "v1",
    }
    assert schema["info"]["version"] == "0.1.2"
    assert "/api/v1/health" in schema["paths"]


def test_cors_preflight_respects_configured_origin():
    app = create_app(Settings(_env_file=None, app_env="production", cors_origins=["https://web.example.com"]))
    with TestClient(app) as client:
        allowed = client.options(
            "/api/v1/health",
            headers={
                "Origin": "https://web.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        denied = client.get("/api/v1/health", headers={"Origin": "http://localhost:3000"})

    assert allowed.status_code == 200
    assert allowed.headers["Access-Control-Allow-Origin"] == "https://web.example.com"
    assert "Access-Control-Allow-Origin" not in denied.headers


def test_missing_route_uses_error_envelope():
    with TestClient(create_app(Settings(_env_file=None))) as client:
        response = client.get("/api/v1/missing")

    assert response.status_code == 404
    assert response.json()["error"] == {
        "code": "not_found",
        "message": "The requested resource was not found.",
        "request_id": response.headers["X-Request-ID"],
    }


def test_validation_errors_omit_submitted_values():
    app = create_app(Settings(_env_file=None))

    @app.get("/__test__/validation")
    def check(count: int) -> int:
        return count

    with TestClient(app) as client:
        response = client.get("/__test__/validation?count=private-test-value")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert response.json()["error"]["fields"] == [{"location": ["query", "count"], "code": "int_parsing"}]
    assert "private-test-value" not in response.text


def test_unexpected_errors_are_sanitized():
    app = create_app(Settings(_env_file=None))

    @app.get("/__test__/failure")
    def fail() -> None:
        raise RuntimeError("private test exception")

    with TestClient(app) as client:
        response = client.get("/__test__/failure")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]
    assert "private test exception" not in response.text
