"""M07 Controlled Evaluation Service comparing Memory-Disabled vs. Memory-Enabled runs."""

from __future__ import annotations

from datetime import date, datetime, timezone
from types import SimpleNamespace
from typing import Any

from app.agents.checklist_agent import AdaptiveOffboardingAgent
from app.agents.groq_client import GroqReasoningClient
from app.core.config import Settings
from app.memory.adapter import HindsightMemoryAdapter
from app.models.offboarding import Employee, ExitCase, SystemAsset
from app.schemas.offboarding import (
    ControlledEvaluationModeMetrics,
    ControlledEvaluationPair,
    ControlledEvaluationReport,
)


class _ControlledMemoryClient:
    """Controlled in-memory Hindsight test double containing relevant + irrelevant historical records."""

    def __init__(self, memories: list[dict[str, Any]]) -> None:
        self._memories = memories

    async def aget_version(self) -> Any:
        return SimpleNamespace(api_version="controlled-eval")

    async def acreate_bank(self, bank_id: str, **_: Any) -> Any:
        return SimpleNamespace(bank_id=bank_id)

    async def aretain(self, bank_id: str, content: str, **_: Any) -> Any:
        return SimpleNamespace(success=True, bank_id=bank_id, items_count=1)

    async def arecall(self, bank_id: str, query: str, **_: Any) -> Any:
        return SimpleNamespace(
            results=[
                SimpleNamespace(
                    id=m["id"],
                    text=m["text"],
                    type="experience",
                    document_id=m["case_id"],
                    metadata={"case_id": m["case_id"]},
                    context="controlled_evaluation",
                    tags=[f"case:{m['case_id']}"],
                )
                for m in self._memories
            ]
        )

    async def areflect(self, bank_id: str, query: str, **_: Any) -> Any:
        relevant_texts = [m["text"] for m in self._memories]
        return SimpleNamespace(
            text="Synthesized controlled reflection across recalled records.",
            based_on=SimpleNamespace(
                memories=[
                    SimpleNamespace(
                        id=m["id"],
                        text=m["text"],
                        type="experience",
                        document_id=m["case_id"],
                        metadata={"case_id": m["case_id"]},
                        tags=[f"case:{m['case_id']}"],
                    )
                    for m in self._memories
                ]
            ),
        )

    async def aclose(self) -> None:
        return None


def _build_eval_scenario_1() -> tuple[Employee, ExitCase, list[dict[str, Any]], list[str], list[str], list[str]]:
    """Scenario 1: Engineering Exit with relevant EXIT-001 + EXIT-002 AND an irrelevant Marketing noise record."""
    emp = Employee(
        id=901,
        employee_code="EVAL-ENG-01",
        full_name="Aarav Mehta (Eval)",
        email="aarav.eval@nexagrid.example",
        role="Software Engineer",
        department="Engineering",
        clearance_tier="ELEVATED",
        employment_type="FULL_TIME",
        manager_name="Vikram Kulkarni (Eval)",
        status="OFFBOARDING",
        assets=[
            SystemAsset(
                id=1,
                employee_id=901,
                system_name="Corporate Email & Identity SSO",
                category="IDENTITY_SSO",
                auth_type="SSO",
                access_level="WRITE",
                is_sole_owner=False,
                continuity_criticality="LOW",
            ),
            SystemAsset(
                id=2,
                employee_id=901,
                system_name="Source code repository",
                category="SOURCE_CODE",
                auth_type="SSH_DEPLOY_KEY",
                access_level="ADMIN",
                is_sole_owner=False,
                continuity_criticality="MEDIUM",
                downstream_dependency="CI/CD Pipeline",
            ),
            SystemAsset(
                id=3,
                employee_id=901,
                system_name="Staging Alerting Webhook",
                category="SAAS_WEBHOOK",
                auth_type="NON_SSO_CREDENTIAL",
                access_level="ADMIN",
                is_sole_owner=False,
                continuity_criticality="HIGH",
                downstream_dependency="Staging Alerts",
            ),
            SystemAsset(
                id=4,
                employee_id=901,
                system_name="Nightly Billing ETL Pipeline (Airflow DAG)",
                category="DATA_PIPELINE",
                auth_type="SERVICE_PRINCIPAL",
                access_level="OWNER",
                is_sole_owner=True,
                continuity_criticality="CRITICAL",
                downstream_dependency="Nightly Revenue Reconciliation",
            ),
        ],
    )
    case = ExitCase(
        id=901,
        case_code="EVAL-CASE-01",
        employee_id=901,
        exit_type="URGENT_TERMINATION",
        target_exit_date=date(2026, 12, 20),
        status="OPEN",
        initiated_by="Eval Harness",
    )
    memories = [
        {
            "id": "mem-1",
            "case_id": "EXIT-001",
            "text": (
                "[Case ID: EXIT-001] Employee Role: Software Engineer\n"
                "Department: Engineering\n"
                "Affected Resource: Source code repository\n"
                "Historical Failure: Separately configured repository credentials were not verified."
            ),
        },
        {
            "id": "mem-2",
            "case_id": "EXIT-002",
            "text": (
                "[Case ID: EXIT-002] Employee Role: Software Engineer\n"
                "Department: Engineering\n"
                "Affected Resource: Staging Alerting Webhook\n"
                "Historical Failure: Staging Alerting Webhook token remained active outside central SSO."
            ),
        },
        {
            "id": "mem-noise",
            "case_id": "EXIT-IRR-99",
            "text": (
                "[Case ID: EXIT-IRR-99] Employee Role: Marketing Coordinator\n"
                "Department: Marketing\n"
                "Affected Resource: Social Media Scheduler\n"
                "Historical Failure: Instagram scheduling password was not rotated after Marketing departure."
            ),
        },
    ]
    expected_keywords = [
        "source code repository",
        "staging alerting webhook",
        "nightly billing etl pipeline",
        "corporate sso",
    ]
    return emp, case, memories, ["EXIT-001", "EXIT-002"], ["EXIT-IRR-99"], expected_keywords


def _build_eval_scenario_2() -> tuple[Employee, ExitCase, list[dict[str, Any]], list[str], list[str], list[str]]:
    """Scenario 2: Finance Operations Exit with irrelevant Engineering memory injected (negative control)."""
    emp = Employee(
        id=902,
        employee_code="EVAL-FIN-02",
        full_name="Priya Nair (Eval)",
        email="priya.eval@nexagrid.example",
        role="Finance Operations Analyst",
        department="Finance",
        clearance_tier="STANDARD",
        employment_type="FULL_TIME",
        manager_name="Ananya Sen (Eval)",
        status="OFFBOARDING",
        assets=[
            SystemAsset(
                id=5,
                employee_id=902,
                system_name="Corporate Email & Identity SSO",
                category="IDENTITY_SSO",
                auth_type="SSO",
                access_level="WRITE",
                is_sole_owner=False,
                continuity_criticality="LOW",
            ),
            SystemAsset(
                id=6,
                employee_id=902,
                system_name="External Vendor Procurement Portal",
                category="VENDOR_PORTAL",
                auth_type="DIRECT_ADMIN",
                access_level="ADMIN",
                is_sole_owner=True,
                continuity_criticality="HIGH",
                downstream_dependency="Monthly Supplier Disbursements",
            ),
        ],
    )
    case = ExitCase(
        id=902,
        case_code="EVAL-CASE-02",
        employee_id=902,
        exit_type="VOLUNTARY_RESIGNATION",
        target_exit_date=date(2026, 12, 22),
        status="OPEN",
        initiated_by="Eval Harness",
    )
    memories = [
        {
            "id": "mem-eng-noise",
            "case_id": "EXIT-001",
            "text": (
                "[Case ID: EXIT-001] Employee Role: Software Engineer\n"
                "Department: Engineering\n"
                "Affected Resource: Source code repository\n"
                "Historical Failure: Separately configured repository SSH deploy keys were not verified."
            ),
        },
        {
            "id": "mem-fin-rel",
            "case_id": "EXIT-FIN-10",
            "text": (
                "[Case ID: EXIT-FIN-10] Employee Role: Finance Operations Analyst\n"
                "Department: Finance\n"
                "Affected Resource: External Vendor Procurement Portal\n"
                "Historical Failure: External Vendor Procurement Portal direct admin access stayed enabled."
            ),
        },
    ]
    expected_keywords = [
        "external vendor procurement portal",
        "corporate sso",
    ]
    return emp, case, memories, ["EXIT-FIN-10"], ["EXIT-001"], expected_keywords


async def _score_mode(
    *,
    agent: AdaptiveOffboardingAgent,
    employee: Employee,
    exit_case: ExitCase,
    memory_enabled: bool,
    expected_case_ids: list[str],
    irrelevant_case_ids: list[str],
    expected_keywords: list[str],
) -> ControlledEvaluationModeMetrics:
    output = await agent.assess_case(
        employee=employee,
        exit_case=exit_case,
        request_id="m07-eval",
        memory_enabled=memory_enabled,
        recall_budget="mid",
    )

    if memory_enabled:
        titles_lower = [item.title.lower() for item in output.adaptive_items]
        memory_items = [i for i in output.adaptive_items if i.source == "hindsight_memory"]
        total_controls = len(output.adaptive_items)
        baseline_controls = sum(1 for i in output.adaptive_items if i.source == "baseline")
        resource_controls = output.comparison.resource_analysis_item_count
        memory_controls = output.comparison.memory_derived_item_count
    else:
        titles_lower = [item.title.lower() for item in output.baseline_items]
        memory_items = []
        total_controls = len(output.baseline_items)
        baseline_controls = len(output.baseline_items)
        resource_controls = 0
        memory_controls = 0

    matched_expected = 0
    missed_expected: list[str] = []
    for kw in expected_keywords:
        if any(kw in title for title in titles_lower):
            matched_expected += 1
        else:
            missed_expected.append(kw)

    coverage = round(matched_expected / len(expected_keywords), 4) if expected_keywords else 1.0

    # Reference accuracy & unnecessary recommendations check
    cited_from_memory: list[str] = []
    for item in memory_items:
        cited_from_memory.extend(item.cited_case_ids)

    unnecessary = sum(1 for ref in cited_from_memory if ref in irrelevant_case_ids)
    if memory_enabled and expected_case_ids:
        correct_refs = sum(1 for ref in expected_case_ids if ref in cited_from_memory)
        ref_accuracy = round(
            correct_refs / max(len(expected_case_ids), len(set(cited_from_memory))),
            4,
        )
    else:
        ref_accuracy = 0.0 if expected_case_ids else 1.0

    return ControlledEvaluationModeMetrics(
        memory_enabled=memory_enabled,
        total_controls=total_controls,
        baseline_controls=baseline_controls,
        resource_analysis_controls=resource_controls,
        memory_derived_controls=memory_controls,
        filtered_irrelevant_count=output.comparison.filtered_irrelevant_count if memory_enabled else 0,
        expected_controls_matched=matched_expected,
        expected_controls_total=len(expected_keywords),
        relevant_control_coverage=coverage,
        missed_expected_controls=missed_expected,
        historical_reference_accuracy=ref_accuracy,
        unnecessary_recommendations=unnecessary,
        latency_ms=output.comparison.latency_ms,
        recalled_case_ids=output.recalled_case_refs if memory_enabled else [],
    )


async def run_controlled_evaluation(settings: Settings) -> ControlledEvaluationReport:
    """Run controlled Memory-Disabled vs. Memory-Enabled + irrelevant-memory negative tests."""
    scenarios_raw = [
        ("EVAL-01", "Software Engineer + Engineering Precedents + Marketing Noise", *_build_eval_scenario_1()),
        ("EVAL-02", "Finance Analyst + Finance Precedent + Engineering Noise", *_build_eval_scenario_2()),
    ]

    pairs: list[ControlledEvaluationPair] = []
    for sc_id, sc_title, emp, case, memories, exp_refs, irr_refs, exp_kws in scenarios_raw:
        adapter = HindsightMemoryAdapter(
            settings,
            client=_ControlledMemoryClient(memories),
            max_retries=0,
        )
        agent = AdaptiveOffboardingAgent(
            memory_adapter=adapter,
            groq_client=GroqReasoningClient(settings),
        )
        disabled_metrics = await _score_mode(
            agent=agent,
            employee=emp,
            exit_case=case,
            memory_enabled=False,
            expected_case_ids=exp_refs,
            irrelevant_case_ids=irr_refs,
            expected_keywords=exp_kws,
        )
        enabled_metrics = await _score_mode(
            agent=agent,
            employee=emp,
            exit_case=case,
            memory_enabled=True,
            expected_case_ids=exp_refs,
            irrelevant_case_ids=irr_refs,
            expected_keywords=exp_kws,
        )
        pairs.append(
            ControlledEvaluationPair(
                scenario_id=sc_id,
                scenario_title=sc_title,
                employee_role=emp.role,
                department=emp.department,
                expected_case_ids=exp_refs,
                irrelevant_case_ids_injected=irr_refs,
                memory_disabled=disabled_metrics,
                memory_enabled=enabled_metrics,
            )
        )

    return ControlledEvaluationReport(
        evaluated_at=datetime.now(timezone.utc),
        execution_mode="controlled_evaluation_harness",
        scenarios=pairs,
        notes=[
            "Controlled comparison holds employee profile, assigned systems, and policy rules constant.",
            "Distinguishes baseline policy controls, deterministic resource/continuity controls, and Hindsight memory-derived controls.",
            "Injects unrelated historical memories (Marketing Social Media in EVAL-01; Engineering Git Repo in EVAL-02) to verify zero false-positive control injection.",
        ],
    )

