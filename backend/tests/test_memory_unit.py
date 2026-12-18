"""M01 unit tests for Hindsight memory configuration, adapter, sanitization, and API routes."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from hindsight_client_api.exceptions import ApiException, UnauthorizedException
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.main import create_app
from app.memory.adapter import HindsightMemoryAdapter


EXIT_001_PAYLOAD: dict[str, Any] = {
    "case_id": "EXIT-001",
    "employee_role": "Software Engineer",
    "department": "Engineering",
    "affected_resource": "Source code repository",
    "failure_description": (
        "Corporate email and VPN access were revoked, but separately configured "
        "repository credentials were not verified."
    ),
    "root_cause": "The standard offboarding workflow omitted repository credential verification.",
    "corrective_action": "An authorized security reviewer verified and resolved the remaining access.",
    "verification_status": "VERIFIED",
    "verified_outcome": "Repository credential verification was confirmed complete.",
    "event_timestamp": "2026-12-01T10:30:00Z",
}


class FakeHindsightClient:
    """Controllable async test double matching HindsightAsyncClientProtocol."""

    def __init__(self) -> None:
        self.retained_items: list[dict[str, Any]] = []
        self.recall_results: list[Any] = []
        self.reflect_response: Any = SimpleNamespace(
            text=(
                "Based on historical case EXIT-001, offboarding checklists for Software Engineer "
                "departures should include an explicit check to verify repository credentials "
                "when applicable, without assuming every departing employee holds separate credentials."
            ),
            based_on=SimpleNamespace(
                memories=[
                    SimpleNamespace(
                        id="fact-exit-001",
                        text="[Case ID: EXIT-001] Standard offboarding omitted repository credential verification.",
                        type="experience",
                        document_id="EXIT-001",
                        metadata={"case_id": "EXIT-001"},
                        tags=["case:EXIT-001"],
                    )
                ]
            ),
        )
        self.bank_response: Any = SimpleNamespace(bank_id="exitshield-test-bank")
        self.version_response: Any = SimpleNamespace(api_version="1.3.2")
        self.retain_response: Any = SimpleNamespace(
            success=True,
            bank_id="exitshield-test-bank",
            items_count=1,
        )
        self.error_queue: list[BaseException] = []
        self.delay_seconds: float = 0.0
        self.calls: list[str] = []

    async def _maybe_fail_or_delay(self, op_name: str) -> None:
        self.calls.append(op_name)
        if self.delay_seconds > 0:
            await asyncio.sleep(self.delay_seconds)
        if self.error_queue:
            raise self.error_queue.pop(0)

    async def aget_version(self) -> Any:
        await self._maybe_fail_or_delay("aget_version")
        return self.version_response

    async def acreate_bank(
        self,
        bank_id: str,
        *,
        retain_mission: str | None = None,
        reflect_mission: str | None = None,
    ) -> Any:
        await self._maybe_fail_or_delay("acreate_bank")
        return self.bank_response

    async def aretain(
        self,
        bank_id: str,
        content: str,
        *,
        timestamp: datetime | str | None = None,
        context: str | None = None,
        document_id: str | None = None,
        metadata: dict[str, str] | None = None,
        tags: list[str] | None = None,
    ) -> Any:
        await self._maybe_fail_or_delay("aretain")
        self.retained_items.append(
            {
                "bank_id": bank_id,
                "content": content,
                "timestamp": timestamp,
                "context": context,
                "document_id": document_id,
                "metadata": metadata,
                "tags": tags,
            }
        )
        return self.retain_response

    async def arecall(
        self,
        bank_id: str,
        query: str,
        *,
        budget: str = "mid",
    ) -> Any:
        await self._maybe_fail_or_delay("arecall")
        return SimpleNamespace(results=list(self.recall_results))

    async def areflect(
        self,
        bank_id: str,
        query: str,
        *,
        budget: str = "low",
        context: str | None = None,
        include_facts: bool = True,
    ) -> Any:
        await self._maybe_fail_or_delay("areflect")
        return self.reflect_response

    async def aclose(self) -> None:
        self.calls.append("aclose")


@pytest.fixture()
def configured_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "m01_unit.db"
    return Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        HINDSIGHT_API_URL="https://api.hindsight.vectorize.io",
        HINDSIGHT_API_KEY=SecretStr("hs_test_valid_looking_key_12345"),
        HINDSIGHT_BANK_ID="exitshield-test-bank",
        HINDSIGHT_TIMEOUT_SECONDS=0.25,
    )


@pytest.fixture()
def unconfigured_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "m01_unconf.db"
    return Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        HINDSIGHT_API_URL="https://api.hindsight.vectorize.io",
        HINDSIGHT_API_KEY=SecretStr("replace_with_hindsight_api_key"),
        HINDSIGHT_BANK_ID="exitshield-test-bank",
        HINDSIGHT_TIMEOUT_SECONDS=5.0,
    )


# 1. Configuration validation
def test_configuration_validation_rejects_invalid_url_timeout_and_bank() -> None:
    with pytest.raises(ValidationError):
        Settings(HINDSIGHT_API_URL="ftp://invalid-endpoint")

    with pytest.raises(ValidationError):
        Settings(HINDSIGHT_TIMEOUT_SECONDS=0)

    with pytest.raises(ValidationError):
        Settings(HINDSIGHT_TIMEOUT_SECONDS=450.0)

    with pytest.raises(ValidationError):
        Settings(HINDSIGHT_BANK_ID="   ")


# 2. Missing credentials
def test_missing_credentials_reported_safely_and_blocks_live_retain(
    unconfigured_settings: Settings,
) -> None:
    app = create_app(unconfigured_settings)
    with TestClient(app) as client:
        status_res = client.get("/api/memory/status")
        assert status_res.status_code == 200
        status_body = status_res.json()
        assert status_body["execution_status"] == "unconfigured"
        assert status_body["execution_mode"] == "unconfigured"
        assert status_body["configured"] is False
        assert status_body["reachable"] is False

        retain_res = client.post("/api/memory/retain", json=EXIT_001_PAYLOAD)
        assert retain_res.status_code == 503
        assert retain_res.json()["error"]["code"] == "MEMORY_NOT_CONFIGURED"


# 3, 4, 5. Successful Retain, Recall, and Reflect (EXIT-001 synthetic workflow in mock mode)
def test_successful_retain_recall_and_reflect_with_mock_client(
    configured_settings: Settings,
) -> None:
    fake_client = FakeHindsightClient()
    fake_client.recall_results = [
        SimpleNamespace(
            id="mem-001",
            text=(
                "[Case ID: EXIT-001] Corporate email and VPN access were revoked, "
                "but separately configured repository credentials were not verified."
            ),
            type="experience",
            document_id="EXIT-001",
            metadata={"case_id": "EXIT-001", "employee_role": "Software Engineer"},
            context="verified_offboarding_experience",
            tags=["case:EXIT-001", "role:software-engineer"],
        )
    ]

    adapter = HindsightMemoryAdapter(
        configured_settings,
        client=fake_client,
        max_retries=1,
        retry_base_delay_seconds=0.01,
    )
    app = create_app(configured_settings, memory_adapter=adapter)

    with TestClient(app) as client:
        status_res = client.get("/api/memory/status")
        assert status_res.status_code == 200
        assert status_res.json()["execution_mode"] == "mock"
        assert status_res.json()["reachable"] is True
        assert status_res.json()["bank_verified"] is True

        # Retain EXIT-001
        retain_res = client.post("/api/memory/retain", json=EXIT_001_PAYLOAD)
        assert retain_res.status_code == 200
        retain_body = retain_res.json()
        assert retain_body["operation"] == "retain"
        assert retain_body["execution_status"] == "retained"
        assert retain_body["execution_mode"] == "mock"
        assert retain_body["case_id"] == "EXIT-001"
        assert retain_body["document_id"] == "EXIT-001"
        assert retain_body["case_references"] == ["EXIT-001"]
        assert len(fake_client.retained_items) == 1

        # Recall EXIT-001
        recall_res = client.post(
            "/api/memory/recall",
            json={
                "query": "developer offboarding failures involving repository credentials",
                "role": "Software Engineer",
                "department": "Engineering",
            },
        )
        assert recall_res.status_code == 200
        recall_body = recall_res.json()
        assert recall_body["operation"] == "recall"
        assert recall_body["execution_status"] == "completed"
        assert recall_body["execution_mode"] == "mock"
        assert recall_body["total_results"] == 1
        assert "EXIT-001" in recall_body["case_references"]
        assert recall_body["results"][0]["case_id"] == "EXIT-001"

        # Reflect on EXIT-001
        reflect_res = client.post(
            "/api/memory/reflect",
            json={
                "query": "How can future developer offboarding cases avoid missed repository credentials?",
                "role": "Software Engineer",
                "department": "Engineering",
            },
        )
        assert reflect_res.status_code == 200
        reflect_body = reflect_res.json()
        assert reflect_body["operation"] == "reflect"
        assert reflect_body["execution_status"] == "completed"
        assert reflect_body["execution_mode"] == "mock"
        assert "EXIT-001" in reflect_body["case_references"]
        assert "when applicable" in reflect_body["reflection"].lower()

        # Mock operations must never mark /health live hindsight_connected=True
        health_res = client.get("/health")
        assert health_res.json()["integrations"]["hindsight"]["connected"] is False


# 6. Empty memory results
def test_empty_memory_results_for_recall_and_reflect(configured_settings: Settings) -> None:
    fake_client = FakeHindsightClient()
    fake_client.recall_results = []
    fake_client.reflect_response = SimpleNamespace(
        text="No relevant historical experiences were found in this memory bank.",
        based_on=SimpleNamespace(memories=[]),
    )

    adapter = HindsightMemoryAdapter(configured_settings, client=fake_client)
    app = create_app(configured_settings, memory_adapter=adapter)

    with TestClient(app) as client:
        recall_res = client.post("/api/memory/recall", json={"query": "unmatched domain query"})
        assert recall_res.status_code == 200
        assert recall_res.json()["execution_status"] == "empty"
        assert recall_res.json()["total_results"] == 0
        assert recall_res.json()["case_references"] == []

        reflect_res = client.post(
            "/api/memory/reflect",
            json={"query": "What lessons exist for unrelated department?"},
        )
        assert reflect_res.status_code == 200
        assert reflect_res.json()["execution_status"] == "empty"
        assert reflect_res.json()["supporting_facts_count"] == 0


# 7. Authentication failure
def test_authentication_failure_is_normalized_and_not_retried(
    configured_settings: Settings,
) -> None:
    fake_client = FakeHindsightClient()
    fake_client.error_queue = [
        UnauthorizedException(status=401, reason="Invalid Bearer token hs_test_valid_looking_key_12345")
    ]
    adapter = HindsightMemoryAdapter(configured_settings, client=fake_client, max_retries=2)
    app = create_app(configured_settings, memory_adapter=adapter)

    with TestClient(app) as client:
        res = client.post("/api/memory/recall", json={"query": "developer offboarding"})

    assert res.status_code == 502
    body = res.json()
    assert body["error"]["code"] == "HINDSIGHT_AUTH_FAILED"
    assert "hs_test_valid_looking_key_12345" not in res.text
    # Auth failure on ensure_bank should fail immediately without retry loops
    assert fake_client.calls.count("acreate_bank") == 1


# 8. Timeout handling
def test_timeout_handling_enforces_configured_limit(configured_settings: Settings) -> None:
    fake_client = FakeHindsightClient()
    fake_client.delay_seconds = 0.6  # Exceeds configured 0.25s timeout
    adapter = HindsightMemoryAdapter(
        configured_settings,
        client=fake_client,
        max_retries=1,
        retry_base_delay_seconds=0.01,
    )
    app = create_app(configured_settings, memory_adapter=adapter)

    with TestClient(app) as client:
        res = client.post("/api/memory/recall", json={"query": "repository credentials"})

    assert res.status_code == 504
    assert res.json()["error"]["code"] == "HINDSIGHT_TIMEOUT"


# 9. Rate limiting (bounded retry recovery + exhausted 429 normalization)
def test_rate_limiting_retries_transient_429_and_normalizes_persistent_429(
    configured_settings: Settings,
) -> None:
    fake_client = FakeHindsightClient()
    adapter = HindsightMemoryAdapter(
        configured_settings,
        client=fake_client,
        max_retries=1,
        retry_base_delay_seconds=0.01,
    )
    app = create_app(configured_settings, memory_adapter=adapter)

    with TestClient(app) as client:
        # First verify transient 429 recovers on retry
        fake_client.error_queue = [ApiException(status=429, reason="Too Many Requests")]
        ok_res = client.post("/api/memory/recall", json={"query": "repository credentials"})
        assert ok_res.status_code == 200

        # Now verify persistent 429 surfaces HTTP 429 HINDSIGHT_RATE_LIMITED
        fake_client.error_queue = [
            ApiException(status=429, reason="Too Many Requests"),
            ApiException(status=429, reason="Too Many Requests"),
        ]
        err_res = client.post("/api/memory/recall", json={"query": "repository credentials"})
        assert err_res.status_code == 429
        assert err_res.json()["error"]["code"] == "HINDSIGHT_RATE_LIMITED"


# 10. Invalid provider responses
def test_invalid_provider_responses_raise_normalized_502(configured_settings: Settings) -> None:
    fake_client = FakeHindsightClient()
    fake_client.retain_response = SimpleNamespace(success=False, items_count=0)
    fake_client.reflect_response = SimpleNamespace(text=None, based_on=None)

    adapter = HindsightMemoryAdapter(configured_settings, client=fake_client, max_retries=0)
    app = create_app(configured_settings, memory_adapter=adapter)

    with TestClient(app) as client:
        bad_retain = client.post("/api/memory/retain", json=EXIT_001_PAYLOAD)
        assert bad_retain.status_code == 502
        assert bad_retain.json()["error"]["code"] == "HINDSIGHT_INVALID_RESPONSE"

        bad_reflect = client.post(
            "/api/memory/reflect",
            json={"query": "How should repository credentials be checked?"},
        )
        assert bad_reflect.status_code == 502
        assert bad_reflect.json()["error"]["code"] == "HINDSIGHT_INVALID_RESPONSE"


# 11. Sensitive information redaction
def test_sensitive_tokens_keys_passwords_and_real_emails_are_redacted_before_retain(
    configured_settings: Settings,
) -> None:
    fake_client = FakeHindsightClient()
    adapter = HindsightMemoryAdapter(configured_settings, client=fake_client)
    app = create_app(configured_settings, memory_adapter=adapter)

    dirty_payload = {
        **EXIT_001_PAYLOAD,
        "case_id": "EXIT-002",
        "failure_description": (
            "Found token ghp_1234567890abcdefABCDEF and password=SuperSecret99! "
            "belonging to real.person@corp-domain.io alongside synthetic user@nexagrid.example "
            "and key -----BEGIN RSA PRIVATE KEY-----\nMIIBOgIBAAJBA...\n-----END RSA PRIVATE KEY-----"
        ),
    }

    with TestClient(app) as client:
        res = client.post("/api/memory/retain", json=dirty_payload)

    assert res.status_code == 200
    assert res.json()["redactions_applied"] is True

    retained_doc = fake_client.retained_items[0]["content"]
    assert "ghp_1234567890abcdefABCDEF" not in retained_doc
    assert "SuperSecret99!" not in retained_doc
    assert "real.person@corp-domain.io" not in retained_doc
    assert "BEGIN RSA PRIVATE KEY" not in retained_doc
    # Synthetic .example address is allowed
    assert "user@nexagrid.example" in retained_doc
    assert "[REDACTED]" in retained_doc
    assert "[REDACTED_PRIVATE_KEY]" in retained_doc
    assert "[REDACTED_EMAIL]" in retained_doc


# 12. Unverified experience rejection
@pytest.mark.parametrize("bad_status", ["UNVERIFIED", "PENDING", "REJECTED"])
def test_unverified_experience_is_rejected_without_calling_provider(
    configured_settings: Settings,
    bad_status: str,
) -> None:
    fake_client = FakeHindsightClient()
    adapter = HindsightMemoryAdapter(configured_settings, client=fake_client)
    app = create_app(configured_settings, memory_adapter=adapter)

    unverified_payload = {**EXIT_001_PAYLOAD, "verification_status": bad_status}

    with TestClient(app) as client:
        res = client.post("/api/memory/retain", json=unverified_payload)

    assert res.status_code == 422
    assert res.json()["error"]["code"] == "UNVERIFIED_EXPERIENCE_REJECTED"
    assert len(fake_client.retained_items) == 0


# 13. Input validation
def test_endpoint_input_validation_rejects_malformed_payloads(
    configured_settings: Settings,
) -> None:
    fake_client = FakeHindsightClient()
    adapter = HindsightMemoryAdapter(configured_settings, client=fake_client)
    app = create_app(configured_settings, memory_adapter=adapter)

    with TestClient(app) as client:
        bad_case = client.post(
            "/api/memory/retain",
            json={**EXIT_001_PAYLOAD, "case_id": "invalid spaces!!"},
        )
        assert bad_case.status_code == 422
        assert bad_case.json()["error"]["code"] == "VALIDATION_ERROR"

        short_recall = client.post("/api/memory/recall", json={"query": "ab"})
        assert short_recall.status_code == 422
        assert short_recall.json()["error"]["code"] == "VALIDATION_ERROR"

        short_reflect = client.post("/api/memory/reflect", json={"query": "why?"})
        assert short_reflect.status_code == 422
        assert short_reflect.json()["error"]["code"] == "VALIDATION_ERROR"

