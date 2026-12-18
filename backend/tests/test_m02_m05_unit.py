"""M02-M05 comprehensive unit tests (employees, exit cases, risk graph, checklist agent, feedback learning & reports)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app
from app.memory.adapter import HindsightMemoryAdapter


class StatefulMockHindsightClient:
    """In-memory Hindsight test double simulating genuine Retain -> Recall -> Reflect across exit cases."""

    def __init__(self) -> None:
        self.stored_memories: list[dict[str, Any]] = [
            {
                "id": "mem-seed-exit-001",
                "case_id": "EXIT-001",
                "text": (
                    "[Case ID: EXIT-001] Corporate email and VPN access were revoked, "
                    "but separately configured Source code repository credentials were not verified."
                ),
                "type": "experience",
                "document_id": "EXIT-001",
                "metadata": {"case_id": "EXIT-001", "employee_role": "Software Engineer"},
                "tags": ["case:EXIT-001", "role:software-engineer"],
            }
        ]

    async def aget_version(self) -> Any:
        return SimpleNamespace(api_version="1.3.0")

    async def acreate_bank(
        self,
        bank_id: str,
        *,
        retain_mission: str | None = None,
        reflect_mission: str | None = None,
    ) -> Any:
        return SimpleNamespace(bank_id=bank_id)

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
        case_id = (metadata or {}).get("case_id") or document_id or "EXIT-NEW"
        self.stored_memories.append(
            {
                "id": f"mem-{len(self.stored_memories) + 1}",
                "case_id": case_id,
                "text": content,
                "type": "experience",
                "document_id": document_id or case_id,
                "metadata": metadata or {"case_id": case_id},
                "tags": tags or [],
            }
        )
        return SimpleNamespace(success=True, bank_id=bank_id, items_count=1)

    async def arecall(
        self,
        bank_id: str,
        query: str,
        *,
        budget: str = "mid",
    ) -> Any:
        results = [
            SimpleNamespace(
                id=m["id"],
                text=m["text"],
                type=m["type"],
                document_id=m["document_id"],
                metadata=m["metadata"],
                context="verified_offboarding_experience",
                tags=m["tags"],
            )
            for m in self.stored_memories
        ]
        return SimpleNamespace(results=results)

    async def areflect(
        self,
        bank_id: str,
        query: str,
        *,
        budget: str = "low",
        context: str | None = None,
        include_facts: bool = True,
    ) -> Any:
        refs = [m["case_id"] for m in self.stored_memories]
        return SimpleNamespace(
            text=(
                f"Synthesizing retained cases ({', '.join(refs)}): verify non-SSO repository "
                "credentials and any learned staging webhook integrations when applicable."
            ),
            based_on=SimpleNamespace(
                memories=[
                    SimpleNamespace(
                        id=m["id"],
                        text=m["text"],
                        type=m["type"],
                        document_id=m["document_id"],
                        metadata=m["metadata"],
                        tags=m["tags"],
                    )
                    for m in self.stored_memories
                ]
            ),
        )

    async def aclose(self) -> None:
        return None


@pytest.fixture()
def m02_m05_client(tmp_path: Path) -> tuple[TestClient, StatefulMockHindsightClient]:
    db_file = tmp_path / "m02_m05_unit.db"
    settings = Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        HINDSIGHT_API_URL="https://api.hindsight.vectorize.io",
        HINDSIGHT_API_KEY=SecretStr("hs_test_mock_key_999999"),
        HINDSIGHT_BANK_ID="exitshield-test-bank",
    )
    fake_hindsight = StatefulMockHindsightClient()
    adapter = HindsightMemoryAdapter(settings, client=fake_hindsight)
    app = create_app(settings, memory_adapter=adapter)
    return TestClient(app), fake_hindsight


def test_employee_profile_and_asset_management_validation(
    m02_m05_client: tuple[TestClient, StatefulMockHindsightClient],
) -> None:
    client, _ = m02_m05_client
    with client:
        # Reject real corporate email domains
        bad_email_res = client.post(
            "/api/employees",
            json={
                "employee_code": "EMP-BAD-01",
                "full_name": "Real Domain Person",
                "email": "person@company.com",
                "role": "Software Engineer",
                "department": "Engineering",
                "manager_name": "Manager One",
            },
        )
        assert bad_email_res.status_code == 422

        # Create synthetic employee + initial asset
        create_res = client.post(
            "/api/employees",
            json={
                "employee_code": "EMP-UNIT-01",
                "full_name": "Kiran Patel (Synthetic)",
                "email": "kiran.patel@nexagrid.example",
                "role": "Platform Engineer",
                "department": "Engineering",
                "clearance_tier": "ELEVATED",
                "employment_type": "FULL_TIME",
                "manager_name": "Meera Nair (Synthetic)",
                "assets": [
                    {
                        "system_name": "Source code repository",
                        "category": "SOURCE_CODE",
                        "auth_type": "SSH_DEPLOY_KEY",
                        "access_level": "ADMIN",
                        "is_sole_owner": False,
                        "continuity_criticality": "MEDIUM",
                        "downstream_dependency": "Build Pipeline",
                    }
                ],
            },
        )
        assert create_res.status_code == 201
        emp = create_res.json()
        assert emp["employee_code"] == "EMP-UNIT-01"
        assert len(emp["assets"]) == 1

        # Add a second asset
        add_asset_res = client.post(
            f"/api/employees/{emp['id']}/assets",
            json={
                "system_name": "Billing ETL Service",
                "category": "DATA_PIPELINE",
                "auth_type": "SERVICE_PRINCIPAL",
                "access_level": "OWNER",
                "is_sole_owner": True,
                "continuity_criticality": "CRITICAL",
                "downstream_dependency": "Revenue Reconciliation",
            },
        )
        assert add_asset_res.status_code == 201
        assert len(add_asset_res.json()["assets"]) == 2


def test_two_case_offboarding_learning_loop_verification_and_report(
    m02_m05_client: tuple[TestClient, StatefulMockHindsightClient],
) -> None:
    client, _ = m02_m05_client
    with client:
        # 1. Seed the two-case synthetic demo
        seed_res = client.post("/api/demo/seed")
        assert seed_res.status_code == 200
        assert seed_res.json()["cases_created"] == 2

        cases = client.get("/api/exits").json()
        case1_id = next(c["id"] for c in cases if c["case_code"] == "CASE-001")
        case2_id = next(c["id"] for c in cases if c["case_code"] == "CASE-002")

        # 2. Assess CASE-001 with Memory Enabled
        c1_assess = client.post(
            f"/api/exits/{case1_id}/assess",
            json={"memory_enabled": True, "recall_budget": "mid"},
        )
        assert c1_assess.status_code == 200
        c1_detail = c1_assess.json()
        assert c1_detail["status"] == "ASSESSED"
        assert c1_detail["risk_level"] in ("HIGH", "CRITICAL")
        assert "EXIT-001" in c1_detail["recalled_case_refs"]
        assert c1_detail["comparison_summary"]["memory_derived_item_count"] == 1
        assert (
            c1_detail["comparison_summary"]["adaptive_item_count"]
            > c1_detail["comparison_summary"]["baseline_item_count"]
        )

        # Verify continuity handoff is ordered BEFORE access revocation
        continuity_orders = [
            i["step_order"] for i in c1_detail["checklist_items"] if i["phase"] == "CONTINUITY_HANDOFF"
        ]
        revocation_orders = [
            i["step_order"] for i in c1_detail["checklist_items"] if i["phase"] == "ACCESS_REVOCATION"
        ]
        assert continuity_orders and revocation_orders
        assert max(continuity_orders) < min(revocation_orders)

        # Verify React Flow dependency graph structure
        graph = c1_detail["dependency_graph"]
        node_types = {n["node_type"] for n in graph["nodes"]}
        assert {"employee", "system", "impact", "memory_precedent"}.issubset(node_types)
        assert len(graph["edges"]) >= len(c1_detail["employee"]["assets"])

        # 3. Attempting to close CASE-001 before verifying CRITICAL/HIGH items must fail (409)
        premature_close = client.post(
            f"/api/exits/{case1_id}/close",
            json={"reviewer_name": "Rohan Verma (Synthetic)"},
        )
        assert premature_close.status_code == 409
        assert premature_close.json()["error"]["code"] == "UNVERIFIED_CRITICAL_CONTROLS"

        # 4. Verify all checklist items on CASE-001
        for item in c1_detail["checklist_items"]:
            ver_res = client.patch(
                f"/api/exits/{case1_id}/checklist/{item['id']}",
                json={
                    "verification_status": "VERIFIED",
                    "reviewer_name": "Rohan Verma (Synthetic)",
                    "reviewer_notes": "Confirmed completed in synthetic audit.",
                },
            )
            assert ver_res.status_code == 200

        # 5. Reject unverified feedback retention (422)
        unverified_fb = client.post(
            f"/api/exits/{case1_id}/feedback",
            json={
                "lesson_case_id": "EXIT-002",
                "affected_resource": "Staging Alerting Webhook",
                "failure_description": "Slack incoming webhook token stayed active after SSO revocation.",
                "corrective_action": "Revoked webhook secret.",
                "verified_outcome": "Webhook removed.",
                "verification_status": "UNVERIFIED",
                "reviewer_name": "Rohan Verma (Synthetic)",
                "retain_to_memory": True,
            },
        )
        assert unverified_fb.status_code == 422
        assert unverified_fb.json()["error"]["code"] == "UNVERIFIED_EXPERIENCE_REJECTED"

        # 6. Retain VERIFIED new discovery (EXIT-002) from CASE-001 into Hindsight
        fb_res = client.post(
            f"/api/exits/{case1_id}/feedback",
            json={
                "lesson_case_id": "EXIT-002",
                "affected_resource": "Staging Alerting Webhook",
                "failure_description": (
                    "Staging Alerting Webhook and personal developer tunnel token remained active "
                    "outside central SSO after Engineering offboarding."
                ),
                "root_cause": "Workspace incoming webhooks were not tracked in IAM.",
                "corrective_action": "Security reviewer audited and rotated the staging webhook secret.",
                "verified_outcome": "Staging Alerting Webhook revocation confirmed.",
                "verification_status": "VERIFIED",
                "reviewer_name": "Rohan Verma (Synthetic)",
                "retain_to_memory": True,
            },
        )
        assert fb_res.status_code == 200
        assert fb_res.json()["feedback"]["retained_in_hindsight"] is True

        # 7. Close CASE-001 & fetch Evidence-Based Assurance Report
        close_res = client.post(
            f"/api/exits/{case1_id}/close",
            json={"reviewer_name": "Rohan Verma (Synthetic)", "sign_off_notes": "All verified."},
        )
        assert close_res.status_code == 200
        assert close_res.json()["status"] == "CLOSED"

        report_res = client.get(f"/api/exits/{case1_id}/report")
        assert report_res.status_code == 200
        report = report_res.json()
        assert report["assurance_status"] == "ASSURED"
        assert "EXIT-001" in report["recalled_case_refs"]
        assert len(report["retained_lessons"]) == 1

        # 8. Assess CASE-002 immediately afterward -> MUST learn EXIT-002!
        c2_assess = client.post(
            f"/api/exits/{case2_id}/assess",
            json={"memory_enabled": True, "recall_budget": "mid"},
        )
        assert c2_assess.status_code == 200
        c2_detail = c2_assess.json()
        assert "EXIT-001" in c2_detail["recalled_case_refs"]
        assert "EXIT-002" in c2_detail["recalled_case_refs"]
        assert c2_detail["comparison_summary"]["memory_derived_item_count"] == 2

        # 9. Verify Two-Case Learning Delta Endpoint
        delta_res = client.get("/api/demo/two-case-summary")
        assert delta_res.status_code == 200
        delta = delta_res.json()
        assert delta["learning_verified"] is True
        assert "EXIT-002" in delta["newly_learned_refs_in_case_two"]
        assert delta["case_two_memory_items"] > delta["case_one_memory_items"]


def test_memory_disabled_baseline_mode_runs_without_hindsight_items(
    m02_m05_client: tuple[TestClient, StatefulMockHindsightClient],
) -> None:
    client, _ = m02_m05_client
    with client:
        client.post("/api/demo/seed")
        cases = client.get("/api/exits").json()
        case1_id = next(c["id"] for c in cases if c["case_code"] == "CASE-001")

        res = client.post(
            f"/api/exits/{case1_id}/assess",
            json={"memory_enabled": False, "recall_budget": "low"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["reasoning_mode"] == "memory_disabled_baseline"
        assert body["recalled_case_refs"] == []
        assert body["comparison_summary"]["memory_derived_item_count"] == 0
        assert body["comparison_summary"]["hindsight_execution_mode"] == "disabled"

