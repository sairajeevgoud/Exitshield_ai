"""M00/M01 backend foundation and health endpoint regression tests."""

from __future__ import annotations

import io
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.errors import AppError
from app.core.logging import CredentialRedactionFilter, redact_sensitive_text
from app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "test_exitshield.db"
    return Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        CORS_ORIGINS=["http://localhost:5173"],
        HINDSIGHT_API_KEY=SecretStr("replace_with_hindsight_api_key"),
        GROQ_API_KEY=SecretStr("replace_with_groq_api_key"),
    )


def test_health_endpoint_returns_ok_and_truthful_provider_state(test_settings: Settings) -> None:
    app = create_app(test_settings)
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert "x-request-id" in response.headers

    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "ExitShield AI"
    assert payload["version"] == "0.8.0"
    assert payload["milestone"] == "M08"
    assert payload["environment"] == "test"
    assert payload["database"] == {"status": "ok", "engine": "sqlite"}

    # Must not claim live Hindsight or Groq connectivity without verified live connection
    assert payload["integrations"]["hindsight"] == {
        "status": "unconfigured_m01",
        "configured": False,
        "connected": False,
    }
    assert payload["integrations"]["groq"] == {
        "status": "unconfigured_m04",
        "configured": False,
        "connected": False,
    }


def test_cors_allows_local_frontend_origin(test_settings: Settings) -> None:
    app = create_app(test_settings)
    with TestClient(app) as client:
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_not_found_returns_consistent_error_envelope(test_settings: Settings) -> None:
    app = create_app(test_settings)
    with TestClient(app) as client:
        response = client.get(
            "/does-not-exist",
            headers={"X-Request-ID": "req-m00-check"},
        )

    assert response.status_code == 404
    assert response.headers.get("x-request-id") == "req-m00-check"
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["request_id"] == "req-m00-check"
    assert isinstance(body["error"]["message"], str)


def test_app_error_and_unhandled_error_handlers(test_settings: Settings) -> None:
    app = create_app(test_settings)

    @app.get("/_test/domain-error")
    def raise_domain_error() -> None:
        raise AppError("Invalid exit state transition.", status_code=409, code="STATE_CONFLICT")

    @app.get("/_test/crash")
    def raise_unexpected() -> None:
        raise RuntimeError("Simulated failure with api_key=super_secret_val")

    with TestClient(app, raise_server_exceptions=False) as client:
        domain_res = client.get("/_test/domain-error")
        assert domain_res.status_code == 409
        assert domain_res.json()["error"]["code"] == "STATE_CONFLICT"

        crash_res = client.get("/_test/crash")
        assert crash_res.status_code == 500
        crash_body = crash_res.json()
        assert crash_body["error"]["code"] == "INTERNAL_SERVER_ERROR"
        assert "super_secret_val" not in crash_res.text


def test_logging_redacts_credentials_and_tokens() -> None:
    explicit_secret = "hs_live_987654321secret"
    raw = (
        f"Connecting with header Authorization: Bearer eyJhbGciOiJIUzI1NiJ9 "
        f"groq=gsk_ABCDEF1234567890 key={explicit_secret} api_key=my_private_token"
    )
    sanitized = redact_sensitive_text(raw, explicit_secrets=[explicit_secret])

    assert explicit_secret not in sanitized
    assert "eyJhbGciOiJIUzI1NiJ9" not in sanitized
    assert "gsk_ABCDEF1234567890" not in sanitized
    assert "my_private_token" not in sanitized
    assert "[REDACTED]" in sanitized

    stream = io.StringIO()
    test_logger = logging.getLogger("exitshield.test_redaction")
    test_logger.handlers.clear()
    test_logger.setLevel(logging.INFO)
    handler = logging.StreamHandler(stream)
    handler.addFilter(CredentialRedactionFilter(explicit_secrets=[explicit_secret]))
    test_logger.addHandler(handler)
    test_logger.propagate = False

    test_logger.info("Loaded key %s and token=%s", explicit_secret, "secret123")
    logged = stream.getvalue()
    assert explicit_secret not in logged
    assert "secret123" not in logged
    assert "[REDACTED]" in logged
