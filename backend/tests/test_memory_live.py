"""Credential-gated live Hindsight Cloud integration & cross-process persistence tests (M01-E/F/G)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.core.config import Settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
LIVE_SETTINGS = Settings()

pytestmark = [
    pytest.mark.live_hindsight,
    pytest.mark.skipif(
        not LIVE_SETTINGS.hindsight_configured,
        reason=(
            "Live Hindsight integration tests skipped: real HINDSIGHT_API_KEY "
            "is not configured in C:\\ExitShieldAI\\.env"
        ),
    ),
]


def _run_isolated_python_process(script_code: str) -> dict[str, object]:
    """Execute a memory operation in an independent OS subprocess to prove cross-process persistence."""
    completed = subprocess.run(
        [sys.executable, "-c", script_code],
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"Subprocess failed with exit code {completed.returncode}.\n"
            f"STDOUT: {completed.stdout}\nSTDERR: {completed.stderr}"
        )
    lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1])


def test_live_hindsight_exit_001_workflow_and_cross_process_persistence() -> None:
    """Execute M01-E (EXIT-001 Retain/Recall/Reflect) and M01-F (separate OS process persistence)."""
    # Process 1: Authenticate, verify bank, and retain EXIT-001 (bounded idempotent document_id="EXIT-001")
    process_1_script = """
import asyncio, json
from app.core.config import Settings
from app.memory.adapter import HindsightMemoryAdapter
from app.schemas.memory import OffboardingExperience, RecallMemoryRequest

async def main():
    settings = Settings()
    adapter = HindsightMemoryAdapter(settings)
    try:
        status = await adapter.check_status(request_id="live-proc1-status")
        assert status.execution_status == "ok", f"Auth/Status failed: {status.message}"
        assert status.reachable is True and status.bank_verified is True

        # Check if EXIT-001 is already present to avoid redundant credit usage
        existing = await adapter.recall_experiences(
            RecallMemoryRequest(query="EXIT-001 Software Engineer repository credentials", budget="low"),
            request_id="live-proc1-precheck",
        )
        retained_now = False
        if "EXIT-001" not in existing.case_references:
            exp = OffboardingExperience(
                case_id="EXIT-001",
                employee_role="Software Engineer",
                department="Engineering",
                affected_resource="Source code repository",
                failure_description="Corporate email and VPN access were revoked, but separately configured repository credentials were not verified.",
                root_cause="The standard offboarding workflow omitted repository credential verification.",
                corrective_action="An authorized security reviewer verified and resolved the remaining access.",
                verification_status="VERIFIED",
                verified_outcome="Repository credential verification was confirmed complete.",
            )
            ret = await adapter.retain_experience(exp, request_id="live-proc1-retain")
            assert ret.execution_status == "retained"
            retained_now = True

        print(json.dumps({
            "bank_id": settings.hindsight_bank_id,
            "status": status.execution_status,
            "retained_now": retained_now,
        }))
    finally:
        await adapter.aclose()

asyncio.run(main())
"""
    proc1_result = _run_isolated_python_process(process_1_script)
    assert proc1_result["status"] == "ok"

    # Process 2: Fresh OS process (Process 1 has terminated) recalls EXIT-001 and reflects on lessons
    process_2_script = """
import asyncio, json
from app.core.config import Settings
from app.memory.adapter import HindsightMemoryAdapter
from app.schemas.memory import RecallMemoryRequest, ReflectMemoryRequest

async def main():
    settings = Settings()
    adapter = HindsightMemoryAdapter(settings)
    try:
        # Wait briefly if Process 1 just ingested EXIT-001 so indexing settles
        recall_res = None
        for _ in range(3):
            recall_res = await adapter.recall_experiences(
                RecallMemoryRequest(
                    query="Software Engineer developer offboarding failure source code repository credentials",
                    role="Software Engineer",
                    department="Engineering",
                    budget="mid",
                ),
                request_id="live-proc2-recall",
            )
            if "EXIT-001" in recall_res.case_references or any("repository" in r.text.lower() for r in recall_res.results):
                break
            await asyncio.sleep(2.0)

        reflect_res = await adapter.reflect_experiences(
            ReflectMemoryRequest(
                query=(
                    "Based on retained offboarding experiences, how can future developer "
                    "offboarding cases avoid overlooked access risks? Phrase recommendations "
                    "conditionally when applicable without assuming unverified credential ownership."
                ),
                role="Software Engineer",
                department="Engineering",
                budget="low",
            ),
            request_id="live-proc2-reflect",
        )

        print(json.dumps({
            "recall_status": recall_res.execution_status,
            "recall_count": recall_res.total_results,
            "recall_case_refs": recall_res.case_references,
            "recall_texts": [r.text for r in recall_res.results[:3]],
            "reflect_status": reflect_res.execution_status,
            "reflect_case_refs": reflect_res.case_references,
            "reflection": reflect_res.reflection,
        }))
    finally:
        await adapter.aclose()

asyncio.run(main())
"""
    proc2_result = _run_isolated_python_process(process_2_script)

    assert proc2_result["recall_status"] == "completed"
    assert int(proc2_result["recall_count"]) >= 1  # type: ignore[arg-type]
    combined_recall = " ".join(proc2_result["recall_texts"]).lower()  # type: ignore[arg-type]
    assert "EXIT-001" in proc2_result["recall_case_refs"] or "repository" in combined_recall  # type: ignore[operator]

    reflection_text = str(proc2_result["reflection"]).lower()
    assert len(reflection_text) > 20
    assert "repository" in reflection_text or "credential" in reflection_text

