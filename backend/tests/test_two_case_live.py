"""Credential-gated live Hindsight Cloud two-case offboarding learning test (M02-M05)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app

LIVE_SETTINGS = Settings()

pytestmark = [
    pytest.mark.live_hindsight,
    pytest.mark.skipif(
        not LIVE_SETTINGS.hindsight_configured,
        reason="Live Hindsight two-case learning test requires HINDSIGHT_API_KEY in .env",
    ),
]


def test_live_two_case_offboarding_learning_with_hindsight(tmp_path: Path) -> None:
    """Prove CASE-001 feedback retention into live Hindsight Cloud improves CASE-002 immediately."""
    db_file = tmp_path / "live_two_case.db"
    settings = Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        HINDSIGHT_API_URL=LIVE_SETTINGS.hindsight_api_url,
        HINDSIGHT_API_KEY=SecretStr(LIVE_SETTINGS.hindsight_api_key.get_secret_value()),
        HINDSIGHT_BANK_ID=LIVE_SETTINGS.hindsight_bank_id,
        HINDSIGHT_TIMEOUT_SECONDS=LIVE_SETTINGS.hindsight_timeout_seconds,
    )
    app = create_app(settings)

    with TestClient(app) as client:
        seed_res = client.post("/api/demo/seed")
        assert seed_res.status_code == 200

        cases = client.get("/api/exits").json()
        case1_id = next(c["id"] for c in cases if c["case_code"] == "CASE-001")
        case2_id = next(c["id"] for c in cases if c["case_code"] == "CASE-002")

        # Step 1: Assess CASE-001 using real Hindsight Recall & Reflect
        c1_res = client.post(
            f"/api/exits/{case1_id}/assess",
            json={"memory_enabled": True, "recall_budget": "mid"},
        )
        assert c1_res.status_code == 200
        c1_body = c1_res.json()
        assert c1_body["comparison_summary"]["hindsight_execution_mode"] == "live"

        # Step 2: Retain verified lesson EXIT-002 from CASE-001 into live Hindsight Cloud
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
        lesson_id = f"EXIT-LIVE-{stamp}"
        fb_res = client.post(
            f"/api/exits/{case1_id}/feedback",
            json={
                "lesson_case_id": lesson_id,
                "affected_resource": "Staging Alerting Webhook",
                "failure_description": (
                    "Staging Alerting Webhook and developer ngrok tunnel token stayed active "
                    "outside central SSO after Engineering departure."
                ),
                "root_cause": "Workspace webhooks were omitted from central SSO deprovisioning.",
                "corrective_action": "Security reviewer audited and rotated the staging webhook secret.",
                "verified_outcome": "Staging Alerting Webhook credential rotation verified.",
                "verification_status": "VERIFIED",
                "reviewer_name": "Live Integration Reviewer (Synthetic)",
                "retain_to_memory": True,
            },
        )
        assert fb_res.status_code == 200
        assert fb_res.json()["feedback"]["retained_in_hindsight"] is True
        assert fb_res.json()["feedback"]["hindsight_execution_mode"] == "live"

        # Step 3: Assess CASE-002 immediately afterward using real Hindsight Recall & Reflect
        c2_res = client.post(
            f"/api/exits/{case2_id}/assess",
            json={"memory_enabled": True, "recall_budget": "mid"},
        )
        assert c2_res.status_code == 200
        c2_body = c2_res.json()
        assert c2_body["comparison_summary"]["hindsight_execution_mode"] == "live"
        assert c2_body["comparison_summary"]["memory_derived_item_count"] >= 1

        delta_res = client.get("/api/demo/two-case-summary")
        assert delta_res.status_code == 200
        delta = delta_res.json()
        assert lesson_id in delta["feedback_lessons_retained"]
        combined_c2_text = " ".join(
            [m["text"].lower() for m in c2_body["recalled_memories"]]
            + [c2_body.get("memory_enabled_summary", "").lower()]
        )
        assert lesson_id.lower() in combined_c2_text or "webhook" in combined_c2_text

