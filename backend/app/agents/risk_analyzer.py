"""M03 contextual security/continuity risk analyzer, relevance filter & React Flow graph builder."""

from __future__ import annotations

import re

from app.models.offboarding import Employee, ExitCase, SystemAsset
from app.schemas.memory import RecalledMemoryItem
from app.schemas.offboarding import (
    CriticalityLevel,
    DependencyGraphResponse,
    GraphEdge,
    GraphNode,
    RiskFinding,
)

NON_SSO_AUTH_TYPES = {"NON_SSO_CREDENTIAL", "SSH_DEPLOY_KEY", "DIRECT_ADMIN", "SERVICE_PRINCIPAL"}
CRITICAL_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

_STOP_TOKENS = {
    "corporate",
    "system",
    "systems",
    "access",
    "account",
    "standard",
    "employee",
    "staff",
    "senior",
    "junior",
    "lead",
    "associate",
    "coordinator",
    "manager",
    "specialist",
    "analyst",
    "operations",
    "general",
    "internal",
    "external",
    "service",
    "platform",
    "portal",
    "source",
    "staging",
    "nightly",
}

_DEPARTMENT_PATTERN = re.compile(r"Department:\s*([^\n\r]+)", re.IGNORECASE)
_ROLE_PATTERN = re.compile(r"Employee Role:\s*([^\n\r]+)", re.IGNORECASE)


def _asset_risk_level(asset: SystemAsset, exit_type: str) -> CriticalityLevel:
    score = 1
    if asset.auth_type in NON_SSO_AUTH_TYPES:
        score = max(score, 3)
    if asset.is_sole_owner:
        score = max(score, 3)
    if asset.continuity_criticality in ("HIGH", "CRITICAL"):
        score = max(score, CRITICAL_RANK[asset.continuity_criticality])
    if asset.access_level in ("ADMIN", "OWNER") and asset.auth_type != "SSO":
        score = max(score, 3)
    if exit_type == "URGENT_TERMINATION" and asset.auth_type != "SSO":
        score = 4

    for label, rank in CRITICAL_RANK.items():
        if rank == score:
            return label  # type: ignore[return-value]
    return "LOW"


def _meaningful_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-z0-9]+", text.lower())
        if len(tok) >= 4 and tok not in _STOP_TOKENS
    }


def matches_asset(memory_text: str, asset: SystemAsset) -> bool:
    """Return True when a recalled memory explicitly aligns with a given employee SystemAsset."""
    lowered_text = memory_text.lower()
    memory_words = set(re.findall(r"[a-z0-9]+", lowered_text))
    asset_tokens = _meaningful_tokens(asset.system_name)
    if asset_tokens and (asset_tokens & memory_words):
        return True

    category_keywords = {
        "SOURCE_CODE": ("repository", "git", "deploy key", "ssh"),
        "SAAS_WEBHOOK": ("webhook", "slack", "tunnel", "ngrok"),
        "DATA_PIPELINE": ("pipeline", "airflow", "etl", "dag", "cron"),
        "CLOUD_INFRA": ("terraform", "aws", "cloud", "iac"),
        "VENDOR_PORTAL": ("vendor", "procurement", "billing portal"),
    }
    for kw in category_keywords.get(asset.category, ()):
        if " " in kw:
            if re.search(rf"\b{re.escape(kw)}\b", lowered_text):
                return True
        elif kw in memory_words:
            return True
    return False


def evaluate_memory_relevance(
    memory: RecalledMemoryItem,
    employee: Employee,
) -> tuple[bool, list[str]]:
    """Determine whether a recalled Hindsight memory is actually relevant to this employee exit.

    Prevents unrelated historical experiences (e.g., Marketing social media credentials when
    offboarding a Software Engineer without social media tools) from injecting spurious controls.
    """
    matched_assets = [asset.system_name for asset in employee.assets if matches_asset(memory.text, asset)]
    if matched_assets:
        return True, matched_assets

    role_tokens = _meaningful_tokens(employee.role)
    dept_tokens = _meaningful_tokens(employee.department)
    mem_lower = memory.text.lower()

    # Check explicit structured metadata headers if present in Hindsight document
    dept_match = _DEPARTMENT_PATTERN.search(memory.text)
    role_match = _ROLE_PATTERN.search(memory.text)
    if dept_match:
        mem_dept_tokens = _meaningful_tokens(dept_match.group(1))
        if mem_dept_tokens and dept_tokens and not (mem_dept_tokens & dept_tokens):
            # Explicitly belongs to a different department with zero asset overlap -> irrelevant
            return False, []
    if role_match:
        mem_role_tokens = _meaningful_tokens(role_match.group(1))
        if mem_role_tokens and role_tokens and not (mem_role_tokens & role_tokens):
            return False, []

    # Unstructured fact check: require role or department token match AND technical/domain context
    has_role_or_dept_overlap = any(tok in mem_lower for tok in (role_tokens | dept_tokens))
    return has_role_or_dept_overlap, []


def analyze_exit_risks(
    employee: Employee,
    exit_case: ExitCase,
    recalled_items: list[RecalledMemoryItem],
) -> tuple[int, CriticalityLevel, list[RiskFinding]]:
    """Compute contextual security, continuity, and relevant memory risk findings.

    Produces a non-probabilistic Heuristic Risk Index (0-100) calibrated across
    exit urgency, non-SSO surface, continuity bottlenecks, and relevant memory precedents.
    """
    findings: list[RiskFinding] = []

    base_score = 10
    urgency_points = {
        "URGENT_TERMINATION": 20,
        "CONTRACTOR_COMPLETION": 10,
        "VOLUNTARY_RESIGNATION": 6,
        "ROLE_TRANSFER": 4,
    }.get(exit_case.exit_type, 6)

    non_sso_count = 0
    critical_continuity_count = 0
    high_continuity_count = 0
    sole_owner_count = 0

    for asset in employee.assets:
        if asset.auth_type in NON_SSO_AUTH_TYPES:
            non_sso_count += 1
            sev: CriticalityLevel = (
                "CRITICAL" if exit_case.exit_type == "URGENT_TERMINATION" else "HIGH"
            )
            findings.append(
                RiskFinding(
                    finding_id=f"SEC-ASSET-{asset.id}",
                    title=f"Non-SSO credential surface on {asset.system_name}",
                    category="SECURITY_ACCESS",
                    severity=sev,
                    affected_resource=asset.system_name,
                    rationale=(
                        f"{asset.system_name} uses {asset.auth_type} ({asset.access_level} access), "
                        "which is not revoked automatically when central corporate SSO is disabled."
                    ),
                    recommended_action=(
                        f"Explicitly audit, rotate, or revoke {asset.auth_type} credentials "
                        f"for {asset.system_name}."
                    ),
                )
            )

        if asset.is_sole_owner or asset.continuity_criticality in ("HIGH", "CRITICAL"):
            if asset.is_sole_owner:
                sole_owner_count += 1
            if asset.continuity_criticality == "CRITICAL":
                critical_continuity_count += 1
            elif asset.continuity_criticality == "HIGH":
                high_continuity_count += 1

            sev = "CRITICAL" if asset.continuity_criticality == "CRITICAL" else "HIGH"
            impact = asset.downstream_dependency or "dependent team operations"
            findings.append(
                RiskFinding(
                    finding_id=f"CONT-ASSET-{asset.id}",
                    title=f"Business continuity bottleneck on {asset.system_name}",
                    category="BUSINESS_CONTINUITY",
                    severity=sev,
                    affected_resource=asset.system_name,
                    rationale=(
                        f"{employee.full_name} is marked as "
                        f"{'sole owner' if asset.is_sole_owner else 'critical operator'} "
                        f"affecting {impact}. Immediate credential deletion risks an outage."
                    ),
                    recommended_action=(
                        f"Transfer ownership and validate service continuity for {impact} "
                        f"BEFORE revoking {asset.system_name} access."
                    ),
                )
            )

    seen_case_ids: set[str] = set()
    relevant_memory_count = 0
    for idx, mem in enumerate(recalled_items, start=1):
        is_relevant, matched_assets = evaluate_memory_relevance(mem, employee)
        if not is_relevant:
            continue

        case_ref = mem.case_id or f"MEM-{idx}"
        if case_ref in seen_case_ids:
            continue
        seen_case_ids.add(case_ref)
        relevant_memory_count += 1

        findings.append(
            RiskFinding(
                finding_id=f"MEM-{case_ref}",
                title=f"Historical precedent {case_ref} applies to {employee.role}",
                category="HISTORICAL_MEMORY",
                severity="HIGH",
                affected_resource=matched_assets[0] if matched_assets else None,
                rationale=f"Hindsight recalled historical case {case_ref}: {mem.text[:280]}",
                recommended_action=(
                    f"Verify controls associated with {case_ref} when applicable to "
                    f"{employee.full_name}'s exit footprint."
                ),
                cited_case_ids=[case_ref] if mem.case_id else [],
            )
        )

    non_sso_points = min(
        24,
        non_sso_count * 7 + (5 if non_sso_count > 0 and exit_case.exit_type == "URGENT_TERMINATION" else 0),
    )
    continuity_points = min(
        24,
        critical_continuity_count * 14 + high_continuity_count * 6 + min(4, sole_owner_count * 4),
    )
    memory_points = min(15, relevant_memory_count * 7)

    heuristic_score = min(100, max(5, base_score + urgency_points + non_sso_points + continuity_points + memory_points))

    if heuristic_score >= 78:
        level: CriticalityLevel = "CRITICAL"
    elif heuristic_score >= 52:
        level = "HIGH"
    elif heuristic_score >= 28:
        level = "MEDIUM"
    else:
        level = "LOW"

    return heuristic_score, level, findings


def build_dependency_graph(
    employee: Employee,
    exit_case: ExitCase,
    recalled_items: list[RecalledMemoryItem],
) -> DependencyGraphResponse:
    """Build an interactive React Flow node/edge graph of access, continuity, and memory links."""
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []

    overall_risk: CriticalityLevel = (
        exit_case.risk_level
        if exit_case.risk_level in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        else "MEDIUM"
    )  # type: ignore[assignment]

    emp_node_id = f"emp-{employee.employee_code}"
    emp_y = max(120, len(employee.assets) * 65)
    nodes.append(
        GraphNode(
            id=emp_node_id,
            node_type="employee",
            label=employee.full_name,
            subtitle=f"{employee.role} • {exit_case.exit_type.replace('_', ' ')}",
            risk_level=overall_risk,
            position={"x": 40, "y": float(emp_y)},
            metadata={
                "employee_code": employee.employee_code,
                "email": employee.email,
                "department": employee.department,
                "clearance_tier": employee.clearance_tier,
                "manager_name": employee.manager_name,
                "case_code": exit_case.case_code,
                "risk_score": exit_case.risk_score,
            },
        )
    )

    impact_y = 40
    for idx, asset in enumerate(employee.assets):
        sys_y = 40 + idx * 135
        sys_node_id = f"sys-{asset.id}"
        asset_risk = _asset_risk_level(asset, exit_case.exit_type)

        nodes.append(
            GraphNode(
                id=sys_node_id,
                node_type="system",
                label=asset.system_name,
                subtitle=f"{asset.auth_type} • {asset.access_level}",
                risk_level=asset_risk,
                position={"x": 380, "y": float(sys_y)},
                metadata={
                    "category": asset.category,
                    "auth_type": asset.auth_type,
                    "access_level": asset.access_level,
                    "is_sole_owner": asset.is_sole_owner,
                    "continuity_criticality": asset.continuity_criticality,
                    "downstream_dependency": asset.downstream_dependency,
                    "notes": asset.notes,
                },
            )
        )

        edges.append(
            GraphEdge(
                id=f"edge-{emp_node_id}-{sys_node_id}",
                source=emp_node_id,
                target=sys_node_id,
                label="Sole Owner" if asset.is_sole_owner else asset.auth_type,
                edge_type="owns_access",
                animated=asset.auth_type in NON_SSO_AUTH_TYPES,
            )
        )

        if asset.downstream_dependency or asset.is_sole_owner:
            imp_node_id = f"imp-{asset.id}"
            imp_label = asset.downstream_dependency or f"{asset.system_name} Operations"
            nodes.append(
                GraphNode(
                    id=imp_node_id,
                    node_type="impact",
                    label=imp_label,
                    subtitle=f"Continuity: {asset.continuity_criticality}",
                    risk_level=asset.continuity_criticality,  # type: ignore[arg-type]
                    position={"x": 740, "y": float(impact_y)},
                    metadata={
                        "asset_id": asset.id,
                        "source_system": asset.system_name,
                        "continuity_criticality": asset.continuity_criticality,
                        "is_sole_owner": asset.is_sole_owner,
                    },
                )
            )
            edges.append(
                GraphEdge(
                    id=f"edge-{sys_node_id}-{imp_node_id}",
                    source=sys_node_id,
                    target=imp_node_id,
                    label="Continuity Impact",
                    edge_type="continuity_dependency",
                    animated=asset.continuity_criticality in ("HIGH", "CRITICAL"),
                )
            )
            impact_y += 125

    seen_cases: set[str] = set()
    mem_y = max(impact_y + 20, 40 + len(employee.assets) * 135)
    for idx, mem in enumerate(recalled_items):
        is_relevant, _ = evaluate_memory_relevance(mem, employee)
        if not is_relevant:
            continue
        case_ref = mem.case_id or f"MEMORY-{idx + 1}"
        if case_ref in seen_cases:
            continue
        seen_cases.add(case_ref)

        mem_node_id = f"mem-{case_ref}"
        nodes.append(
            GraphNode(
                id=mem_node_id,
                node_type="memory_precedent",
                label=f"Hindsight Precedent: {case_ref}",
                subtitle=mem.text[:85] + ("..." if len(mem.text) > 85 else ""),
                risk_level="HIGH",
                position={"x": 740, "y": float(mem_y)},
                metadata={
                    "case_id": case_ref,
                    "memory_type": mem.memory_type,
                    "full_text": mem.text,
                },
            )
        )
        mem_y += 120

        matched_sys_nodes = [
            f"sys-{asset.id}" for asset in employee.assets if matches_asset(mem.text, asset)
        ]
        targets = matched_sys_nodes if matched_sys_nodes else [emp_node_id]
        for target_id in targets:
            edges.append(
                GraphEdge(
                    id=f"edge-{mem_node_id}-{target_id}",
                    source=target_id,
                    target=mem_node_id,
                    label="Recalled Lesson",
                    edge_type="memory_precedent",
                    animated=True,
                )
            )

    return DependencyGraphResponse(
        exit_case_id=exit_case.id,
        case_code=exit_case.case_code,
        nodes=nodes,
        edges=edges,
    )
