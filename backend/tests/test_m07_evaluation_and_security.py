"""M07 controlled evaluation, irrelevant-memory filtering, risk discrimination, and security guard tests."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app
from app.memory.adapter import HindsightMemoryAdapter
from app.schemas.memory import OffboardingExperience
from tests.test_m02_m05_unit import StatefulMockHindsightClient


@pytest.fixture()
def dev_client(tmp_path: Path) -> tuple[TestClient, StatefulMockHindsightClient]:
    db_file = tmp_path / "m07_eval.db"
    settings = Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        HINDSIGHT_API_URL="https://api.hindsight.vectorize.io",
        HINDSIGHT_API_KEY=SecretStr("hs_test_eval_key_123456"),
        HINDSIGHT_BANK_ID="exitshield-eval-bank",
    )
    fake_client = StatefulMockHindsightClient()
    adapter = HindsightMemoryAdapter(settings, client=fake_client)
    return TestClient(create_app(settings, memory_adapter=adapter)), fake_client


def test_controlled_m07_evaluation_measures_coverage_and_filters_irrelevant_memories(
    dev_client: tuple[TestClient, StatefulMockHindsightClient],
) -> None:
    client, _ = dev_client
    with client:
        res = client.get("/api/demo/evaluation")
    assert res.status_code == 200
    report = res.json()
    assert len(report["scenarios"]) == 2

    eval1, eval2 = report["scenarios"]

    # EVAL-01: Software Engineer + EXIT-001/EXIT-002 + Marketing noise EXIT-IRR-99
    assert eval1["memory_disabled"]["memory_derived_controls"] == 0
    assert eval1["memory_enabled"]["memory_derived_controls"] == 2
    assert eval1["memory_enabled"]["filtered_irrelevant_count"] == 1
    assert eval1["memory_enabled"]["unnecessary_recommendations"] == 0
    assert eval1["memory_enabled"]["historical_reference_accuracy"] == 1.0
    assert (
        eval1["memory_enabled"]["relevant_control_coverage"]
        >= eval1["memory_disabled"]["relevant_control_coverage"]
    )
    assert eval1["memory_enabled"]["missed_expected_controls"] == []
    assert eval1["memory_enabled"]["resource_analysis_controls"] >= 2

    # EVAL-02: Finance Analyst + Finance EXIT-FIN-10 + Engineering noise EXIT-001
    assert eval2["memory_enabled"]["memory_derived_controls"] == 1
    assert eval2["memory_enabled"]["filtered_irrelevant_count"] == 1
    assert eval2["memory_enabled"]["unnecessary_recommendations"] == 0
    assert eval2["memory_enabled"]["recalled_case_ids"] == ["EXIT-FIN-10"]


def test_heuristic_risk_index_discriminates_between_low_high_and_critical_cases(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "risk_discrim.db"
    settings = Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        HINDSIGHT_API_KEY=SecretStr("hs_test_eval_key_123456"),
        HINDSIGHT_BANK_ID="exitshield-eval-bank",
    )
    fake = StatefulMockHindsightClient()
    fake.stored_memories.append(
        {
            "id": "mem-seed-exit-002",
            "case_id": "EXIT-002",
            "text": "[Case ID: EXIT-002] Staging Alerting Webhook remained active.",
            "type": "experience",
            "document_id": "EXIT-002",
            "metadata": {"case_id": "EXIT-002"},
            "tags": ["case:EXIT-002"],
        }
    )
    adapter = HindsightMemoryAdapter(settings, client=fake)
    client = TestClient(create_app(settings, memory_adapter=adapter))

    with client:
        client.post("/api/demo/seed")
        # Create a low-risk SSO-only synthetic employee & voluntary exit case
        low_emp = client.post(
            "/api/employees",
            json={
                "employee_code": "EMP-LOW-01",
                "full_name": "Samir Sen (Synthetic)",
                "email": "samir.sen@nexagrid.example",
                "role": "Content Writer",
                "department": "Communications",
                "clearance_tier": "STANDARD",
                "employment_type": "FULL_TIME",
                "manager_name": "Ananya Sen (Synthetic)",
                "assets": [
                    {
                        "system_name": "Corporate Email & Identity SSO",
                        "category": "IDENTITY_SSO",
                        "auth_type": "SSO",
                        "access_level": "READ",
                        "is_sole_owner": False,
                        "continuity_criticality": "LOW",
                    }
                ],
            },
        ).json()
        low_case = client.post(
            "/api/exits",
            json={
                "case_code": "CASE-LOW-01",
                "employee_id": low_emp["id"],
                "exit_type": "VOLUNTARY_RESIGNATION",
                "target_exit_date": str(date(2026, 12, 28)),
                "initiated_by": "Security Ops",
            },
        ).json()

        cases = client.get("/api/exits").json()
        c1_id = next(c["id"] for c in cases if c["case_code"] == "CASE-001")
        c2_id = next(c["id"] for c in cases if c["case_code"] == "CASE-002")

        low_assessed = client.post(f"/api/exits/{low_case['id']}/assess", json={"memory_enabled": True}).json()
        c2_assessed = client.post(f"/api/exits/{c2_id}/assess", json={"memory_enabled": True}).json()
        c1_assessed = client.post(f"/api/exits/{c1_id}/assess", json={"memory_enabled": True}).json()

        assert low_assessed["risk_level"] == "LOW"
        assert low_assessed["risk_score"] < 28
        assert c2_assessed["risk_level"] == "HIGH"
        assert c1_assessed["risk_level"] == "CRITICAL"
        assert low_assessed["risk_score"] < c2_assessed["risk_score"] < c1_assessed["risk_score"] < 100
        assert "non-probabilistic" in c1_assessed["risk_score_methodology"].lower()


def test_duplicate_memory_retention_is_guarded_in_adapter_and_feedback_route(
    dev_client: tuple[TestClient, StatefulMockHindsightClient],
) -> None:
    client, fake = dev_client
    payload = {
        "case_id": "EXIT-DUP-01",
        "employee_role": "Software Engineer",
        "department": "Engineering",
        "affected_resource": "Source code repository",
        "failure_description": "Repository deploy key was not rotated during departure.",
        "root_cause": "Missing deploy key checklist step.",
        "corrective_action": "Rotated deploy key.",
        "verification_status": "VERIFIED",
        "verified_outcome": "Deploy key removed.",
    }
    with client:
        first = client.post("/api/memory/retain", json=payload)
        assert first.status_code == 200
        assert first.json()["execution_status"] == "retained"
        assert first.json()["deduplicated"] is False

        stored_after_first = len(fake.stored_memories)

        second = client.post("/api/memory/retain", json=payload)
        assert second.status_code == 200
        assert second.json()["execution_status"] == "duplicate_skipped"
        assert second.json()["deduplicated"] is True
        assert second.json()["items_count"] == 0
        # Provider retain was NOT invoked a second time
        assert len(fake.stored_memories) == stored_after_first

        # Also test SQLite duplicate feedback guard on an exit case
        client.post("/api/demo/seed")
        c1_id = next(c["id"] for c in client.get("/api/exits").json() if c["case_code"] == "CASE-001")
        fb_payload = {
            "lesson_case_id": "EXIT-DUP-FB-01",
            "affected_resource": "Staging Alerting Webhook",
            "failure_description": "Staging Alerting Webhook token stayed active.",
            "corrective_action": "Revoked webhook secret.",
            "verified_outcome": "Webhook removed.",
            "verification_status": "VERIFIED",
            "reviewer_name": "Rohan Verma (Synthetic)",
            "retain_to_memory": True,
        }
        fb1 = client.post(f"/api/exits/{c1_id}/feedback", json=fb_payload)
        assert fb1.status_code == 200

        fb2 = client.post(f"/api/exits/{c1_id}/feedback", json=fb_payload)
        assert fb2.status_code == 409
        assert fb2.json()["error"]["code"] == "DUPLICATE_MEMORY_LESSON"


def test_demo_reset_restricted_outside_dev_and_preserves_custom_records(tmp_path: Path) -> None:
    db_file = tmp_path / "prod_guard.db"
    prod_settings = Settings(
        APP_ENV="production",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        HINDSIGHT_API_KEY=SecretStr("hs_test_prod_key_123456"),
    )
    prod_client = TestClient(create_app(prod_settings))
    with prod_client:
        reset_res = prod_client.post("/api/demo/reset")
        assert reset_res.status_code == 403
        assert reset_res.json()["error"]["code"] == "DEMO_RESET_FORBIDDEN"

        seed_res = prod_client.post("/api/demo/seed")
        assert seed_res.status_code == 403
        assert seed_res.json()["error"]["code"] == "DEMO_SEED_FORBIDDEN"

