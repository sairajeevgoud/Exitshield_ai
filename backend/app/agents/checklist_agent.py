"""M04 Adaptive Offboarding Checklist Agent & 3-Way Memory Comparison."""

from __future__ import annotations

import time
from dataclasses import dataclass

from app.agents.groq_client import GroqReasoningClient
from app.agents.risk_analyzer import (
    NON_SSO_AUTH_TYPES,
    evaluate_memory_relevance,
)
from app.memory.adapter import HindsightMemoryAdapter
from app.models.offboarding import Employee, ExitCase
from app.schemas.memory import (
    RecallMemoryRequest,
    RecalledMemoryItem,
    ReflectMemoryRequest,
)
from app.schemas.offboarding import (
    BaselineChecklistItem,
    ChecklistPhase,
    ChecklistSource,
    ComparisonSummary,
    CriticalityLevel,
)


@dataclass(slots=True)
class GeneratedChecklistItemSpec:
    step_order: int
    phase: ChecklistPhase
    title: str
    description: str
    priority: CriticalityLevel
    source: ChecklistSource
    affected_resource: str | None
    cited_case_ids: list[str]
    evidence_note: str | None


@dataclass(slots=True)
class AgentAssessmentOutput:
    baseline_items: list[BaselineChecklistItem]
    adaptive_items: list[GeneratedChecklistItemSpec]
    recalled_items: list[RecalledMemoryItem]
    recalled_case_refs: list[str]
    reflection_summary: str
    reasoning_mode: str
    comparison: ComparisonSummary


def generate_baseline_checklist(employee: Employee) -> list[BaselineChecklistItem]:
    """Generate a static Memory-Disabled baseline offboarding checklist (FR-08 control)."""
    return [
        BaselineChecklistItem(
            step_order=10,
            phase="ACCESS_REVOCATION",
            title="Disable primary corporate SSO & email account",
            description=(
                f"Deactivate central directory and corporate email access for {employee.full_name}."
            ),
            priority="HIGH",
            affected_resource="Corporate Email & Identity SSO",
        ),
        BaselineChecklistItem(
            step_order=20,
            phase="ACCESS_REVOCATION",
            title="Revoke corporate VPN session and certificates",
            description="Terminate active VPN profiles at the scheduled offboarding cutoff.",
            priority="MEDIUM",
            affected_resource="Corporate VPN",
        ),
        BaselineChecklistItem(
            step_order=30,
            phase="ACCESS_REVOCATION",
            title="Collect company workstation & physical badge",
            description="Confirm physical hardware and office access badge return with IT/Facilities.",
            priority="MEDIUM",
            affected_resource="Corporate Endpoint",
        ),
        BaselineChecklistItem(
            step_order=40,
            phase="FINAL_AUDIT",
            title="Complete standard HR & manager exit sign-off",
            description="Record final payroll/HR clearance and manager acknowledgment.",
            priority="LOW",
            affected_resource=None,
        ),
    ]


def _extract_lesson_title(mem: RecalledMemoryItem, matched_asset_name: str | None) -> str:
    lowered = mem.text.lower()
    case_prefix = f"[{mem.case_id}] " if mem.case_id else ""

    if matched_asset_name:
        return (
            f"{case_prefix}Verify separately configured {matched_asset_name} credentials "
            "(when applicable)"
        )
    if "repository" in lowered or "git" in lowered or "deploy key" in lowered:
        return (
            f"{case_prefix}Verify separately configured source code repository credentials "
            "(when applicable)"
        )
    if "webhook" in lowered or "slack" in lowered or "tunnel" in lowered or "ngrok" in lowered:
        return (
            f"{case_prefix}Audit staging webhooks and developer tunnel tokens (when applicable)"
        )
    if "pipeline" in lowered or "airflow" in lowered or "etl" in lowered or "cron" in lowered:
        return (
            f"{case_prefix}Confirm scheduled pipeline service ownership handoff (when applicable)"
        )
    if "terraform" in lowered or "cloud" in lowered:
        return (
            f"{case_prefix}Audit non-SSO cloud/IaC API tokens (when applicable)"
        )
    if "vendor" in lowered or "procurement" in lowered:
        return (
            f"{case_prefix}Verify external vendor portal admin privileges (when applicable)"
        )
    snippet = mem.text.strip().splitlines()[0]
    if len(snippet) > 78:
        snippet = snippet[:75].rstrip() + "..."
    return f"{case_prefix}Verify historical risk pattern: {snippet}"


class AdaptiveOffboardingAgent:
    """Orchestrates real Hindsight Recall/Reflect + resource continuity + optional Groq synthesis."""

    def __init__(
        self,
        memory_adapter: HindsightMemoryAdapter,
        groq_client: GroqReasoningClient,
    ) -> None:
        self._memory = memory_adapter
        self._groq = groq_client

    async def assess_case(
        self,
        *,
        employee: Employee,
        exit_case: ExitCase,
        request_id: str,
        memory_enabled: bool = True,
        recall_budget: str = "mid",
    ) -> AgentAssessmentOutput:
        started_at = time.perf_counter()
        baseline_items = generate_baseline_checklist(employee)
        adaptive_items: list[GeneratedChecklistItemSpec] = []

        # 1. Resource & Continuity Analysis (ordered BEFORE revocation)
        continuity_count = 0
        resource_analysis_count = 0
        missed_by_baseline_resource: list[str] = []

        for idx, asset in enumerate(employee.assets):
            if asset.is_sole_owner or asset.continuity_criticality in ("HIGH", "CRITICAL"):
                continuity_count += 1
                resource_analysis_count += 1
                impact = asset.downstream_dependency or f"{asset.system_name} operations"
                title = f"Transfer ownership of {asset.system_name} prior to revocation"
                adaptive_items.append(
                    GeneratedChecklistItemSpec(
                        step_order=10 + idx,
                        phase="CONTINUITY_HANDOFF",
                        title=title,
                        description=(
                            f"Reassign sole-owner / service-principal governance for {impact} to a "
                            f"designated backup engineer before disabling credentials."
                        ),
                        priority="CRITICAL" if asset.continuity_criticality == "CRITICAL" else "HIGH",
                        source="dependency_continuity",
                        affected_resource=asset.system_name,
                        cited_case_ids=[],
                        evidence_note=(
                            f"Resource analysis: criticality={asset.continuity_criticality}, "
                            f"sole_owner={asset.is_sole_owner}, downstream={impact}"
                        ),
                    )
                )
                missed_by_baseline_resource.append(title)

        for idx, asset in enumerate(employee.assets):
            if asset.auth_type in NON_SSO_AUTH_TYPES:
                resource_analysis_count += 1
                title = f"Audit {asset.auth_type} access on {asset.system_name}"
                adaptive_items.append(
                    GeneratedChecklistItemSpec(
                        step_order=30 + idx,
                        phase="CREDENTIAL_VERIFICATION",
                        title=title,
                        description=(
                            f"Verify and revoke non-SSO access ({asset.access_level}) on "
                            f"{asset.system_name}; central SSO deactivation will not terminate this path."
                        ),
                        priority=(
                            "CRITICAL" if exit_case.exit_type == "URGENT_TERMINATION" else "HIGH"
                        ),
                        source="dependency_continuity",
                        affected_resource=asset.system_name,
                        cited_case_ids=[],
                        evidence_note=f"Resource analysis: {asset.auth_type} ({asset.access_level}).",
                    )
                )
                missed_by_baseline_resource.append(title)

        relevant_recalled_items: list[RecalledMemoryItem] = []
        recalled_case_refs: list[str] = []
        filtered_irrelevant_refs: list[str] = []
        reflection_summary = ""
        hindsight_mode = "disabled"
        memory_derived_count = 0
        missed_by_baseline_memory: list[str] = []

        if memory_enabled:
            asset_names = ", ".join(a.system_name for a in employee.assets) or "standard corporate systems"
            recall_query = (
                f"{employee.role} in {employee.department} offboarding failures, overlooked "
                f"credentials, and continuity incidents involving {asset_names}"
            )
            recall_resp = await self._memory.recall_experiences(
                RecallMemoryRequest(
                    query=recall_query,
                    role=employee.role,
                    department=employee.department,
                    max_results=12,
                    budget=recall_budget,  # type: ignore[arg-type]
                ),
                request_id=request_id,
            )
            hindsight_mode = recall_resp.execution_mode

            # Filter out irrelevant/unrelated historical memories before generating controls
            grouped_by_case: dict[str, tuple[RecalledMemoryItem, list[str]]] = {}
            for item in recall_resp.results:
                is_relevant, matched_assets = evaluate_memory_relevance(item, employee)
                if not is_relevant:
                    if item.case_id and item.case_id not in filtered_irrelevant_refs:
                        filtered_irrelevant_refs.append(item.case_id)
                    continue
                relevant_recalled_items.append(item)
                if item.case_id and item.case_id not in recalled_case_refs:
                    recalled_case_refs.append(item.case_id)
                key = item.case_id or f"FACT-{len(grouped_by_case) + 1}"
                if key not in grouped_by_case:
                    grouped_by_case[key] = (item, matched_assets)

            reflect_query = (
                f"Based on retained offboarding cases for {employee.role} ({employee.department}) "
                f"with systems [{asset_names}], what overlooked access credentials, shadow tools, "
                "or continuity hazards should be verified? Recommend checks conditionally when "
                "applicable without assuming unverified credential ownership."
            )
            reflect_resp = await self._memory.reflect_experiences(
                ReflectMemoryRequest(
                    query=reflect_query,
                    role=employee.role,
                    department=employee.department,
                    context=f"Exit type: {exit_case.exit_type}. Assigned resources: {asset_names}.",
                    budget="low",
                ),
                request_id=request_id,
            )
            reflection_summary = reflect_resp.reflection
            for ref in reflect_resp.case_references:
                if ref not in recalled_case_refs and ref not in filtered_irrelevant_refs:
                    # Only propagate reflection references when relevant recall items exist
                    if relevant_recalled_items:
                        recalled_case_refs.append(ref)

            mem_step = 45
            for case_key, (mem, matched_assets) in grouped_by_case.items():
                matched_name = matched_assets[0] if matched_assets else None
                title = _extract_lesson_title(mem, matched_name)

                cited = [mem.case_id] if mem.case_id else []
                adaptive_items.append(
                    GeneratedChecklistItemSpec(
                        step_order=mem_step,
                        phase="CREDENTIAL_VERIFICATION",
                        title=title,
                        description=(
                            f"Hindsight memory recalled historical incident {case_key}. "
                            f"Confirm whether this resource or credential pattern applies to "
                            f"{employee.full_name} and verify full revocation/handoff. "
                            f"Precedent summary: {mem.text[:400]}"
                        ),
                        priority="CRITICAL" if matched_assets else "HIGH",
                        source="hindsight_memory",
                        affected_resource=matched_name,
                        cited_case_ids=cited,
                        evidence_note=f"Hindsight Recall ({hindsight_mode}) • {case_key}",
                    )
                )
                memory_derived_count += 1
                missed_by_baseline_memory.append(title)
                mem_step += 1

            groq_summary = await self._groq.synthesize_assurance_guidance(
                employee_summary=(
                    f"{employee.full_name} ({employee.role}, {employee.department}), "
                    f"Exit: {exit_case.exit_type}, Systems: {asset_names}"
                ),
                recalled_precedents=[
                    f"[{m.case_id or 'MEM'}] {m.text}" for m in relevant_recalled_items[:6]
                ],
                reflection_summary=reflection_summary,
            )
            if groq_summary:
                reflection_summary = groq_summary
                reasoning_mode = f"hindsight_{hindsight_mode}_plus_groq"
            else:
                reasoning_mode = f"hindsight_{hindsight_mode}_grounded"
        else:
            reasoning_mode = "memory_disabled_baseline"

        # 3. Standard Baseline Policy Controls (Step order 70..100)
        for base in baseline_items:
            adaptive_items.append(
                GeneratedChecklistItemSpec(
                    step_order=60 + base.step_order,
                    phase=base.phase,
                    title=base.title,
                    description=base.description,
                    priority=base.priority,
                    source="baseline",
                    affected_resource=base.affected_resource,
                    cited_case_ids=[],
                    evidence_note="Mandatory baseline offboarding control.",
                )
            )

        adaptive_items.sort(key=lambda item: item.step_order)
        latency_ms = max(1, int((time.perf_counter() - started_at) * 1000))

        comparison = ComparisonSummary(
            baseline_item_count=len(baseline_items),
            adaptive_item_count=len(adaptive_items),
            resource_analysis_item_count=resource_analysis_count,
            memory_derived_item_count=memory_derived_count,
            continuity_item_count=continuity_count,
            filtered_irrelevant_count=len(filtered_irrelevant_refs),
            filtered_irrelevant_refs=filtered_irrelevant_refs,
            recalled_case_ids=recalled_case_refs,
            missed_by_baseline=missed_by_baseline_memory + missed_by_baseline_resource,
            missed_by_baseline_resource=missed_by_baseline_resource,
            missed_by_baseline_memory=missed_by_baseline_memory,
            hindsight_execution_mode=hindsight_mode,
            latency_ms=latency_ms,
        )

        return AgentAssessmentOutput(
            baseline_items=baseline_items,
            adaptive_items=adaptive_items,
            recalled_items=relevant_recalled_items,
            recalled_case_refs=recalled_case_refs,
            reflection_summary=reflection_summary,
            reasoning_mode=reasoning_mode,
            comparison=comparison,
        )
