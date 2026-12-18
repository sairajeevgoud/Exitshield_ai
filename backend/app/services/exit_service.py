"""Domain services for M02-M05 employee registry, exit cases, verification, learning & reports."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.agents.checklist_agent import AdaptiveOffboardingAgent
from app.agents.groq_client import GroqReasoningClient
from app.agents.risk_analyzer import analyze_exit_risks, build_dependency_graph
from app.core.config import Settings
from app.core.errors import AppError
from app.memory.adapter import HindsightMemoryAdapter
from app.memory.exceptions import UnverifiedExperienceError
from app.models.offboarding import (
    ChecklistItem,
    Employee,
    ExitCase,
    ReviewerFeedback,
    SystemAsset,
)
from app.schemas.memory import OffboardingExperience, RecalledMemoryItem
from app.schemas.offboarding import (
    AssessExitCaseRequest,
    BaselineChecklistItem,
    ChecklistItemRead,
    ChecklistItemVerifyRequest,
    ComparisonSummary,
    DependencyGraphResponse,
    EmployeeCreate,
    EmployeeRead,
    ExitAssuranceReport,
    ExitCaseCloseRequest,
    ExitCaseCreate,
    ExitCaseDetail,
    ExitCaseSummary,
    RecalledPrecedentSummary,
    ReviewerFeedbackCreate,
    ReviewerFeedbackRead,
    RiskFinding,
    SystemAssetCreate,
    SystemAssetRead,
    TwoCaseLearningComparison,
)


def _load_json_list(raw: str) -> list[Any]:
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except Exception:
        return []


def _load_json_dict(raw: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def employee_to_schema(employee: Employee) -> EmployeeRead:
    return EmployeeRead(
        id=employee.id,
        employee_code=employee.employee_code,
        full_name=employee.full_name,
        email=employee.email,
        role=employee.role,
        department=employee.department,
        clearance_tier=employee.clearance_tier,
        employment_type=employee.employment_type,
        manager_name=employee.manager_name,
        status=employee.status,
        created_at=employee.created_at,
        assets=[
            SystemAssetRead(
                id=a.id,
                employee_id=a.employee_id,
                system_name=a.system_name,
                category=a.category,
                auth_type=a.auth_type,
                access_level=a.access_level,
                is_sole_owner=a.is_sole_owner,
                continuity_criticality=a.continuity_criticality,
                downstream_dependency=a.downstream_dependency,
                notes=a.notes,
            )
            for a in employee.assets
        ],
    )


def checklist_item_to_schema(item: ChecklistItem) -> ChecklistItemRead:
    return ChecklistItemRead(
        id=item.id,
        exit_case_id=item.exit_case_id,
        step_order=item.step_order,
        phase=item.phase,
        title=item.title,
        description=item.description,
        priority=item.priority,
        source=item.source,
        affected_resource=item.affected_resource,
        cited_case_ids=[str(x) for x in _load_json_list(item.cited_case_ids_json)],
        evidence_note=item.evidence_note,
        verification_status=item.verification_status,
        reviewer_name=item.reviewer_name,
        reviewer_notes=item.reviewer_notes,
        verified_at=item.verified_at,
    )


def feedback_to_schema(fb: ReviewerFeedback) -> ReviewerFeedbackRead:
    return ReviewerFeedbackRead(
        id=fb.id,
        exit_case_id=fb.exit_case_id,
        lesson_case_id=fb.lesson_case_id,
        affected_resource=fb.affected_resource,
        failure_description=fb.failure_description,
        root_cause=fb.root_cause,
        corrective_action=fb.corrective_action,
        verified_outcome=fb.verified_outcome,
        verification_status=fb.verification_status,
        reviewer_name=fb.reviewer_name,
        retained_in_hindsight=fb.retained_in_hindsight,
        hindsight_document_id=fb.hindsight_document_id,
        hindsight_execution_mode=fb.hindsight_execution_mode,
        created_at=fb.created_at,
    )


def _load_exit_case_or_404(session: Session, case_id: int) -> ExitCase:
    exit_case = session.scalar(
        select(ExitCase)
        .where(ExitCase.id == case_id)
        .options(
            selectinload(ExitCase.employee).selectinload(Employee.assets),
            selectinload(ExitCase.checklist_items),
            selectinload(ExitCase.feedback_entries),
        )
    )
    if exit_case is None:
        raise AppError(f"Exit case {case_id} was not found.", status_code=404, code="EXIT_CASE_NOT_FOUND")
    return exit_case


def _recalled_items_from_case(exit_case: ExitCase) -> list[RecalledMemoryItem]:
    raw_list = _load_json_list(exit_case.recalled_memories_json)
    items: list[RecalledMemoryItem] = []
    for entry in raw_list:
        if isinstance(entry, dict) and isinstance(entry.get("text"), str):
            items.append(
                RecalledMemoryItem(
                    id=entry.get("id"),
                    case_id=entry.get("case_id"),
                    text=entry["text"],
                    memory_type=entry.get("memory_type"),
                )
            )
    return items


def build_exit_case_detail(exit_case: ExitCase) -> ExitCaseDetail:
    recalled_items = _recalled_items_from_case(exit_case)
    recalled_refs = [str(x) for x in _load_json_list(exit_case.recalled_case_refs_json)]
    risk_findings = [RiskFinding(**item) for item in _load_json_list(exit_case.risk_findings_json)]
    baseline_items = [
        BaselineChecklistItem(**item) for item in _load_json_list(exit_case.baseline_checklist_json)
    ]
    comp_dict = _load_json_dict(exit_case.comparison_summary_json)
    comparison = ComparisonSummary(**comp_dict) if comp_dict else None
    graph = build_dependency_graph(exit_case.employee, exit_case, recalled_items)

    return ExitCaseDetail(
        id=exit_case.id,
        case_code=exit_case.case_code,
        employee=employee_to_schema(exit_case.employee),
        exit_type=exit_case.exit_type,
        target_exit_date=exit_case.target_exit_date,
        status=exit_case.status,
        initiated_by=exit_case.initiated_by,
        notes=exit_case.notes,
        risk_score=exit_case.risk_score,
        risk_level=exit_case.risk_level,
        reasoning_mode=exit_case.reasoning_mode,
        memory_enabled_summary=exit_case.memory_enabled_summary,
        recalled_case_refs=recalled_refs,
        recalled_memories=[
            RecalledPrecedentSummary(
                id=m.id,
                case_id=m.case_id,
                text=m.text,
                memory_type=m.memory_type,
            )
            for m in recalled_items
        ],
        risk_findings=risk_findings,
        baseline_checklist=baseline_items,
        comparison_summary=comparison,
        checklist_items=[checklist_item_to_schema(c) for c in exit_case.checklist_items],
        feedback_entries=[feedback_to_schema(f) for f in exit_case.feedback_entries],
        dependency_graph=graph,
        assessed_at=exit_case.assessed_at,
        created_at=exit_case.created_at,
        updated_at=exit_case.updated_at,
    )


# ---------------------------------------------------------------------------
# Employee CRUD (M02 / FR-01)
# ---------------------------------------------------------------------------


def list_employees(session: Session) -> list[EmployeeRead]:
    rows = session.scalars(
        select(Employee).options(selectinload(Employee.assets)).order_by(Employee.id)
    ).all()
    return [employee_to_schema(emp) for emp in rows]


def get_employee(session: Session, employee_id: int) -> EmployeeRead:
    emp = session.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .options(selectinload(Employee.assets))
    )
    if emp is None:
        raise AppError(f"Employee {employee_id} not found.", status_code=404, code="EMPLOYEE_NOT_FOUND")
    return employee_to_schema(emp)


def create_employee(session: Session, payload: EmployeeCreate) -> EmployeeRead:
    duplicate_code = session.scalar(
        select(Employee).where(Employee.employee_code == payload.employee_code)
    )
    if duplicate_code:
        raise AppError(
            f"Employee code '{payload.employee_code}' already exists.",
            status_code=409,
            code="DUPLICATE_EMPLOYEE_CODE",
        )
    duplicate_email = session.scalar(select(Employee).where(Employee.email == payload.email))
    if duplicate_email:
        raise AppError(
            f"Employee email '{payload.email}' already exists.",
            status_code=409,
            code="DUPLICATE_EMPLOYEE_EMAIL",
        )

    employee = Employee(
        employee_code=payload.employee_code,
        full_name=payload.full_name.strip(),
        email=payload.email,
        role=payload.role.strip(),
        department=payload.department.strip(),
        clearance_tier=payload.clearance_tier,
        employment_type=payload.employment_type,
        manager_name=payload.manager_name.strip(),
        status="ACTIVE",
        assets=[
            SystemAsset(
                system_name=a.system_name.strip(),
                category=a.category,
                auth_type=a.auth_type,
                access_level=a.access_level,
                is_sole_owner=a.is_sole_owner,
                continuity_criticality=a.continuity_criticality,
                downstream_dependency=a.downstream_dependency.strip() if a.downstream_dependency else None,
                notes=a.notes.strip() if a.notes else None,
            )
            for a in payload.assets
        ],
    )
    session.add(employee)
    session.commit()
    session.refresh(employee)
    return get_employee(session, employee.id)


def add_employee_asset(
    session: Session,
    employee_id: int,
    payload: SystemAssetCreate,
) -> EmployeeRead:
    emp = session.scalar(select(Employee).where(Employee.id == employee_id))
    if emp is None:
        raise AppError(f"Employee {employee_id} not found.", status_code=404, code="EMPLOYEE_NOT_FOUND")
    asset = SystemAsset(
        employee_id=emp.id,
        system_name=payload.system_name.strip(),
        category=payload.category,
        auth_type=payload.auth_type,
        access_level=payload.access_level,
        is_sole_owner=payload.is_sole_owner,
        continuity_criticality=payload.continuity_criticality,
        downstream_dependency=payload.downstream_dependency.strip() if payload.downstream_dependency else None,
        notes=payload.notes.strip() if payload.notes else None,
    )
    session.add(asset)
    session.commit()
    session.expire_all()
    return get_employee(session, emp.id)


# ---------------------------------------------------------------------------
# Exit Case Lifecycle, Risk Assessment & Adaptive Checklist (M02-M04)
# ---------------------------------------------------------------------------


def list_exit_cases(session: Session) -> list[ExitCaseSummary]:
    cases = session.scalars(
        select(ExitCase)
        .options(
            selectinload(ExitCase.employee),
            selectinload(ExitCase.checklist_items),
            selectinload(ExitCase.feedback_entries),
        )
        .order_by(ExitCase.id)
    ).all()
    summaries: list[ExitCaseSummary] = []
    for c in cases:
        total_items = len(c.checklist_items)
        verified_items = sum(1 for item in c.checklist_items if item.verification_status == "VERIFIED")
        summaries.append(
            ExitCaseSummary(
                id=c.id,
                case_code=c.case_code,
                employee_id=c.employee_id,
                employee_code=c.employee.employee_code,
                employee_name=c.employee.full_name,
                employee_role=c.employee.role,
                department=c.employee.department,
                exit_type=c.exit_type,
                target_exit_date=c.target_exit_date,
                status=c.status,
                risk_score=c.risk_score,
                risk_level=c.risk_level,
                recalled_case_refs=[str(x) for x in _load_json_list(c.recalled_case_refs_json)],
                checklist_total=total_items,
                checklist_verified=verified_items,
                feedback_count=len(c.feedback_entries),
                assessed_at=c.assessed_at,
                created_at=c.created_at,
            )
        )
    return summaries


def create_exit_case(session: Session, payload: ExitCaseCreate) -> ExitCaseDetail:
    duplicate = session.scalar(select(ExitCase).where(ExitCase.case_code == payload.case_code))
    if duplicate:
        raise AppError(
            f"Exit case code '{payload.case_code}' already exists.",
            status_code=409,
            code="DUPLICATE_EXIT_CASE_CODE",
        )
    emp = session.scalar(select(Employee).where(Employee.id == payload.employee_id))
    if emp is None:
        raise AppError(
            f"Employee {payload.employee_id} not found.",
            status_code=404,
            code="EMPLOYEE_NOT_FOUND",
        )

    emp.status = "OFFBOARDING"
    exit_case = ExitCase(
        case_code=payload.case_code,
        employee_id=emp.id,
        exit_type=payload.exit_type,
        target_exit_date=payload.target_exit_date,
        status="OPEN",
        initiated_by=payload.initiated_by.strip(),
        notes=payload.notes.strip() if payload.notes else None,
    )
    session.add(exit_case)
    session.commit()
    session.expire_all()
    return build_exit_case_detail(_load_exit_case_or_404(session, exit_case.id))


def get_exit_case_detail(session: Session, case_id: int) -> ExitCaseDetail:
    return build_exit_case_detail(_load_exit_case_or_404(session, case_id))


def get_exit_case_graph(session: Session, case_id: int) -> DependencyGraphResponse:
    exit_case = _load_exit_case_or_404(session, case_id)
    return build_dependency_graph(exit_case.employee, exit_case, _recalled_items_from_case(exit_case))


async def assess_exit_case(
    session: Session,
    *,
    case_id: int,
    payload: AssessExitCaseRequest,
    memory_adapter: HindsightMemoryAdapter,
    settings: Settings,
    request_id: str,
) -> ExitCaseDetail:
    exit_case = _load_exit_case_or_404(session, case_id)
    employee = exit_case.employee

    groq_client = GroqReasoningClient(settings)
    agent = AdaptiveOffboardingAgent(memory_adapter=memory_adapter, groq_client=groq_client)

    assessment = await agent.assess_case(
        employee=employee,
        exit_case=exit_case,
        request_id=request_id,
        memory_enabled=payload.memory_enabled,
        recall_budget=payload.recall_budget,
    )

    risk_score, risk_level, risk_findings = analyze_exit_risks(
        employee,
        exit_case,
        assessment.recalled_items,
    )

    # Replace generated checklist items cleanly and expire cached identity-map relations
    exit_case.checklist_items.clear()
    session.flush()

    for spec in assessment.adaptive_items:
        exit_case.checklist_items.append(
            ChecklistItem(
                exit_case_id=exit_case.id,
                step_order=spec.step_order,
                phase=spec.phase,
                title=spec.title,
                description=spec.description,
                priority=spec.priority,
                source=spec.source,
                affected_resource=spec.affected_resource,
                cited_case_ids_json=json.dumps(spec.cited_case_ids),
                evidence_note=spec.evidence_note,
                verification_status="PENDING",
            )
        )

    exit_case.status = "ASSESSED"
    exit_case.risk_score = risk_score
    exit_case.risk_level = risk_level
    exit_case.reasoning_mode = assessment.reasoning_mode
    exit_case.memory_enabled_summary = assessment.reflection_summary
    exit_case.recalled_case_refs_json = json.dumps(assessment.recalled_case_refs)
    exit_case.recalled_memories_json = json.dumps(
        [
            {
                "id": m.id,
                "case_id": m.case_id,
                "text": m.text,
                "memory_type": m.memory_type,
            }
            for m in assessment.recalled_items
        ]
    )
    exit_case.risk_findings_json = json.dumps([f.model_dump() for f in risk_findings])
    exit_case.baseline_checklist_json = json.dumps(
        [b.model_dump() for b in assessment.baseline_items]
    )
    exit_case.comparison_summary_json = json.dumps(assessment.comparison.model_dump())
    exit_case.assessed_at = datetime.now(timezone.utc)

    session.commit()
    session.expire_all()
    return build_exit_case_detail(_load_exit_case_or_404(session, exit_case.id))


# ---------------------------------------------------------------------------
# M05: Human Verification, Feedback Learning Loop, Close & Report
# ---------------------------------------------------------------------------


def verify_checklist_item(
    session: Session,
    *,
    case_id: int,
    item_id: int,
    payload: ChecklistItemVerifyRequest,
) -> ExitCaseDetail:
    exit_case = _load_exit_case_or_404(session, case_id)
    item = session.scalar(
        select(ChecklistItem).where(
            ChecklistItem.id == item_id,
            ChecklistItem.exit_case_id == exit_case.id,
        )
    )
    if item is None:
        raise AppError(
            f"Checklist item {item_id} not found on exit case {case_id}.",
            status_code=404,
            code="CHECKLIST_ITEM_NOT_FOUND",
        )

    item.verification_status = payload.verification_status
    item.reviewer_name = payload.reviewer_name.strip()
    item.reviewer_notes = payload.reviewer_notes.strip() if payload.reviewer_notes else None
    item.verified_at = None if payload.verification_status == "PENDING" else datetime.now(timezone.utc)

    if exit_case.status in ("OPEN", "ASSESSED") and payload.verification_status != "PENDING":
        exit_case.status = "IN_REVIEW"

    session.commit()
    session.expire_all()
    return build_exit_case_detail(_load_exit_case_or_404(session, exit_case.id))


async def submit_reviewer_feedback(
    session: Session,
    *,
    case_id: int,
    payload: ReviewerFeedbackCreate,
    memory_adapter: HindsightMemoryAdapter,
    request_id: str,
) -> tuple[ReviewerFeedbackRead, ExitCaseDetail]:
    exit_case = _load_exit_case_or_404(session, case_id)

    retained = False
    doc_id: str | None = None
    exec_mode: str | None = None

    if payload.retain_to_memory:
        if payload.verification_status != "VERIFIED":
            raise UnverifiedExperienceError(
                "Only VERIFIED reviewer findings may be retained into Hindsight persistent memory."
            )

        existing_duplicate = session.scalar(
            select(ReviewerFeedback).where(
                ReviewerFeedback.exit_case_id == exit_case.id,
                ReviewerFeedback.lesson_case_id == payload.lesson_case_id,
                ReviewerFeedback.retained_in_hindsight.is_(True),
            )
        )
        if existing_duplicate is not None:
            raise AppError(
                f"Lesson '{payload.lesson_case_id}' was already retained into Hindsight for {exit_case.case_code}.",
                status_code=409,
                code="DUPLICATE_MEMORY_LESSON",
            )

        experience = OffboardingExperience(
            case_id=payload.lesson_case_id,
            employee_role=exit_case.employee.role,
            department=exit_case.employee.department,
            affected_resource=payload.affected_resource.strip(),
            failure_description=payload.failure_description.strip(),
            root_cause=payload.root_cause.strip() if payload.root_cause else None,
            corrective_action=payload.corrective_action.strip(),
            verification_status="VERIFIED",
            verified_outcome=payload.verified_outcome.strip(),
            event_timestamp=datetime.now(timezone.utc),
        )
        retain_res = await memory_adapter.retain_experience(experience, request_id=request_id)
        retained = True
        doc_id = retain_res.document_id
        exec_mode = retain_res.execution_mode

    feedback = ReviewerFeedback(
        exit_case_id=exit_case.id,
        lesson_case_id=payload.lesson_case_id,
        affected_resource=payload.affected_resource.strip(),
        failure_description=payload.failure_description.strip(),
        root_cause=payload.root_cause.strip() if payload.root_cause else None,
        corrective_action=payload.corrective_action.strip(),
        verified_outcome=payload.verified_outcome.strip(),
        verification_status=payload.verification_status,
        reviewer_name=payload.reviewer_name.strip(),
        retained_in_hindsight=retained,
        hindsight_document_id=doc_id,
        hindsight_execution_mode=exec_mode,
    )
    session.add(feedback)
    if exit_case.status in ("OPEN", "ASSESSED"):
        exit_case.status = "IN_REVIEW"

    session.commit()
    session.refresh(feedback)
    fb_schema = feedback_to_schema(feedback)
    session.expire_all()
    return fb_schema, build_exit_case_detail(_load_exit_case_or_404(session, exit_case.id))


def close_exit_case(
    session: Session,
    *,
    case_id: int,
    payload: ExitCaseCloseRequest,
) -> ExitCaseDetail:
    exit_case = _load_exit_case_or_404(session, case_id)
    if not exit_case.checklist_items:
        raise AppError(
            "Exit case cannot be closed before running risk & adaptive checklist assessment.",
            status_code=409,
            code="EXIT_CASE_NOT_ASSESSED",
        )

    pending_critical = [
        item.title
        for item in exit_case.checklist_items
        if item.verification_status in ("PENDING", "FLAGGED_GAP")
        and item.priority in ("CRITICAL", "HIGH")
    ]
    if pending_critical:
        raise AppError(
            f"Cannot close exit case: {len(pending_critical)} CRITICAL/HIGH control(s) remain unverified or flagged.",
            status_code=409,
            code="UNVERIFIED_CRITICAL_CONTROLS",
            details=[{"pending_item": title} for title in pending_critical],
        )

    exit_case.status = "CLOSED"
    exit_case.employee.status = "OFFBOARDED"
    note_suffix = f"\n[CLOSED by {payload.reviewer_name.strip()}]"
    if payload.sign_off_notes:
        note_suffix += f" {payload.sign_off_notes.strip()}"
    exit_case.notes = (exit_case.notes or "") + note_suffix

    session.commit()
    session.expire_all()
    return build_exit_case_detail(_load_exit_case_or_404(session, exit_case.id))


def generate_exit_assurance_report(session: Session, case_id: int) -> ExitAssuranceReport:
    detail = get_exit_case_detail(session, case_id)
    items = detail.checklist_items

    verified_controls = [i for i in items if i.verification_status == "VERIFIED"]
    outstanding_controls = [
        i for i in items if i.verification_status in ("PENDING", "FLAGGED_GAP")
    ]
    waived_count = sum(1 for i in items if i.verification_status == "WAIVED")

    assurance_status = (
        "ASSURED"
        if detail.assessed_at is not None and len(outstanding_controls) == 0
        else "ACTION_REQUIRED"
    )

    summary_counts = {
        "total": len(items),
        "verified": len(verified_controls),
        "outstanding": len(outstanding_controls),
        "waived": waived_count,
    }

    lines = [
        f"# ExitShield AI — Exit Assurance Report ({detail.case_code})",
        "",
        f"- **Assurance Status:** {assurance_status}",
        f"- **Employee:** {detail.employee.full_name} ({detail.employee.employee_code})",
        f"- **Role / Department:** {detail.employee.role} — {detail.employee.department}",
        f"- **Exit Type:** {detail.exit_type} | **Case Status:** {detail.status}",
        f"- **Risk Heuristic Index:** {detail.risk_level} ({detail.risk_score}/100 — non-probabilistic prioritization index)",
        f"- **Reasoning Mode:** {detail.reasoning_mode or 'unassessed'}",
        f"- **Hindsight Cited Precedents:** {', '.join(detail.recalled_case_refs) or 'None'}",
        "",
        "## Controls Summary",
        f"- Total: {summary_counts['total']} | Verified: {summary_counts['verified']} | Outstanding: {summary_counts['outstanding']} | Waived: {summary_counts['waived']}",
        "",
        "## Verified Controls",
    ]
    if verified_controls:
        for ctrl in verified_controls:
            cites = f" [Precedent: {', '.join(ctrl.cited_case_ids)}]" if ctrl.cited_case_ids else ""
            lines.append(f"- [x] **{ctrl.title}** ({ctrl.priority}, {ctrl.source}){cites} — Verified by {ctrl.reviewer_name or 'Reviewer'}")
    else:
        lines.append("- None verified yet.")

    lines.extend(["", "## Retained Organizational Lessons (Hindsight)"])
    if detail.feedback_entries:
        for fb in detail.feedback_entries:
            lines.append(
                f"- **{fb.lesson_case_id}** ({fb.affected_resource}): {fb.failure_description} "
                f"[Retained in Hindsight: {fb.retained_in_hindsight}]"
            )
    else:
        lines.append("- No new feedback lessons submitted for this case yet.")

    return ExitAssuranceReport(
        exit_case_id=detail.id,
        case_code=detail.case_code,
        generated_at=datetime.now(timezone.utc),
        assurance_status=assurance_status,  # type: ignore[arg-type]
        employee_name=detail.employee.full_name,
        employee_role=detail.employee.role,
        department=detail.employee.department,
        exit_type=detail.exit_type,
        case_status=detail.status,
        risk_score=detail.risk_score,
        risk_level=detail.risk_level,
        reasoning_mode=detail.reasoning_mode,
        checklist_summary=summary_counts,
        recalled_case_refs=detail.recalled_case_refs,
        risk_findings=detail.risk_findings,
        verified_controls=verified_controls,
        outstanding_controls=outstanding_controls,
        retained_lessons=detail.feedback_entries,
        comparison_summary=detail.comparison_summary,
        markdown_report="\n".join(lines),
    )


def get_two_case_learning_comparison(session: Session) -> TwoCaseLearningComparison:
    case1 = session.scalar(
        select(ExitCase)
        .where(ExitCase.case_code == "CASE-001")
        .options(selectinload(ExitCase.checklist_items), selectinload(ExitCase.feedback_entries))
    )
    case2 = session.scalar(
        select(ExitCase)
        .where(ExitCase.case_code == "CASE-002")
        .options(selectinload(ExitCase.checklist_items), selectinload(ExitCase.feedback_entries))
    )
    if case1 is None or case2 is None:
        raise AppError(
            "Two-case demo records (CASE-001 and CASE-002) are not seeded yet.",
            status_code=404,
            code="DEMO_CASES_NOT_FOUND",
        )

    c1_refs = [str(x) for x in _load_json_list(case1.recalled_case_refs_json)]
    c2_refs = [str(x) for x in _load_json_list(case2.recalled_case_refs_json)]
    new_refs = [r for r in c2_refs if r not in c1_refs]

    c1_mem_items = [i for i in case1.checklist_items if i.source == "hindsight_memory"]
    c2_mem_items = [i for i in case2.checklist_items if i.source == "hindsight_memory"]

    c1_titles = {i.title for i in case1.checklist_items}
    new_titles_in_c2 = [i.title for i in c2_mem_items if i.title not in c1_titles]
    feedback_lessons = [
        fb.lesson_case_id for fb in case1.feedback_entries if fb.retained_in_hindsight
    ]

    learning_verified = bool(
        case1.assessed_at
        and case2.assessed_at
        and feedback_lessons
        and (
            any(lesson in c2_refs for lesson in feedback_lessons)
            or len(new_titles_in_c2) > 0
        )
    )

    if learning_verified:
        summary = (
            f"Persistent organizational learning verified: Case 1 retained lesson(s) "
            f"{', '.join(feedback_lessons)} into Hindsight, and Case 2 recalled "
            f"{', '.join(c2_refs)} to generate {len(c2_mem_items)} memory-derived control(s)."
        )
    else:
        summary = (
            "Run Assessment on CASE-001, retain a verified reviewer discovery on CASE-001, "
            "and then run Assessment on CASE-002 to observe live cross-case learning."
        )

    return TwoCaseLearningComparison(
        case_one_code=case1.case_code,
        case_two_code=case2.case_code,
        case_one_status=case1.status,
        case_two_status=case2.status,
        case_one_recalled_refs=c1_refs,
        case_two_recalled_refs=c2_refs,
        newly_learned_refs_in_case_two=new_refs,
        case_one_memory_items=len(c1_mem_items),
        case_two_memory_items=len(c2_mem_items),
        newly_added_titles_in_case_two=new_titles_in_c2,
        feedback_lessons_retained=feedback_lessons,
        learning_verified=learning_verified,
        summary=summary,
    )
