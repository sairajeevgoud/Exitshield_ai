"""Validated Pydantic schemas for M02-M05 employees, exit cases, risks, checklists & learning."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

CODE_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,63}$")

ClearanceTier = Literal["STANDARD", "ELEVATED", "PRIVILEGED"]
EmploymentType = Literal["FULL_TIME", "CONTRACTOR"]
EmployeeStatus = Literal["ACTIVE", "OFFBOARDING", "OFFBOARDED"]

AssetCategory = Literal[
    "IDENTITY_SSO",
    "SOURCE_CODE",
    "CLOUD_INFRA",
    "DATA_PIPELINE",
    "SAAS_WEBHOOK",
    "VENDOR_PORTAL",
]
AuthType = Literal[
    "SSO",
    "NON_SSO_CREDENTIAL",
    "SERVICE_PRINCIPAL",
    "SSH_DEPLOY_KEY",
    "DIRECT_ADMIN",
]
AccessLevel = Literal["READ", "WRITE", "ADMIN", "OWNER"]
CriticalityLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]

ExitType = Literal[
    "VOLUNTARY_RESIGNATION",
    "URGENT_TERMINATION",
    "CONTRACTOR_COMPLETION",
    "ROLE_TRANSFER",
]
ExitCaseStatus = Literal["OPEN", "ASSESSED", "IN_REVIEW", "CLOSED"]
RiskLevel = Literal["UNASSESSED", "LOW", "MEDIUM", "HIGH", "CRITICAL"]

ChecklistPhase = Literal[
    "CONTINUITY_HANDOFF",
    "CREDENTIAL_VERIFICATION",
    "ACCESS_REVOCATION",
    "FINAL_AUDIT",
]
ChecklistSource = Literal["baseline", "dependency_continuity", "hindsight_memory"]
ItemVerificationStatus = Literal["PENDING", "VERIFIED", "FLAGGED_GAP", "WAIVED"]
FeedbackVerificationStatus = Literal["VERIFIED", "UNVERIFIED", "PENDING"]


def _validate_code(value: str, field_name: str) -> str:
    cleaned = value.strip().upper()
    if not CODE_PATTERN.match(cleaned):
        raise ValueError(
            f"{field_name} must be 2-64 alphanumeric characters (hyphens/underscores allowed)."
        )
    return cleaned


def _validate_synthetic_email(value: str) -> str:
    cleaned = value.strip().lower()
    if "@" not in cleaned or "." not in cleaned.split("@", 1)[1]:
        raise ValueError("Must be a valid email address.")
    domain = cleaned.split("@", 1)[1]
    if not (
        domain.endswith(".example")
        or domain in ("example.com", "example.org", "example.net")
    ):
        raise ValueError(
            "Only synthetic email domains (*.example, example.com/org/net) are permitted in ExitShield AI."
        )
    return cleaned


# ---------------------------------------------------------------------------
# M02: Employee & System Asset Schemas (FR-01)
# ---------------------------------------------------------------------------


class SystemAssetCreate(BaseModel):
    system_name: str = Field(..., min_length=2, max_length=160)
    category: AssetCategory
    auth_type: AuthType
    access_level: AccessLevel = "WRITE"
    is_sole_owner: bool = False
    continuity_criticality: CriticalityLevel = "LOW"
    downstream_dependency: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=1000)


class SystemAssetRead(BaseModel):
    id: int
    employee_id: int
    system_name: str
    category: str
    auth_type: str
    access_level: str
    is_sole_owner: bool
    continuity_criticality: str
    downstream_dependency: str | None = None
    notes: str | None = None


class EmployeeCreate(BaseModel):
    employee_code: str = Field(..., min_length=2, max_length=64)
    full_name: str = Field(..., min_length=2, max_length=160)
    email: str = Field(..., min_length=5, max_length=180)
    role: str = Field(..., min_length=2, max_length=120)
    department: str = Field(..., min_length=2, max_length=120)
    clearance_tier: ClearanceTier = "STANDARD"
    employment_type: EmploymentType = "FULL_TIME"
    manager_name: str = Field(..., min_length=2, max_length=160)
    assets: list[SystemAssetCreate] = Field(default_factory=list)

    @field_validator("employee_code")
    @classmethod
    def check_code(cls, value: str) -> str:
        return _validate_code(value, "employee_code")

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        return _validate_synthetic_email(value)


class EmployeeRead(BaseModel):
    id: int
    employee_code: str
    full_name: str
    email: str
    role: str
    department: str
    clearance_tier: str
    employment_type: str
    manager_name: str
    status: str
    created_at: datetime
    assets: list[SystemAssetRead] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# M03-M04: Risk Intelligence, Graph Visualization, Adaptive Checklist & Diff
# ---------------------------------------------------------------------------


class RiskFinding(BaseModel):
    finding_id: str
    title: str
    category: Literal["SECURITY_ACCESS", "BUSINESS_CONTINUITY", "HISTORICAL_MEMORY"]
    severity: CriticalityLevel
    affected_resource: str | None = None
    rationale: str
    recommended_action: str
    cited_case_ids: list[str] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str
    node_type: Literal["employee", "system", "impact", "memory_precedent"]
    label: str
    subtitle: str | None = None
    risk_level: CriticalityLevel = "LOW"
    position: dict[str, float]
    metadata: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str
    edge_type: Literal["owns_access", "continuity_dependency", "memory_precedent"]
    animated: bool = False


class DependencyGraphResponse(BaseModel):
    exit_case_id: int
    case_code: str
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class BaselineChecklistItem(BaseModel):
    step_order: int
    phase: ChecklistPhase
    title: str
    description: str
    priority: CriticalityLevel
    source: Literal["baseline"] = "baseline"
    affected_resource: str | None = None


class ChecklistItemRead(BaseModel):
    id: int
    exit_case_id: int
    step_order: int
    phase: str
    title: str
    description: str
    priority: str
    source: str
    affected_resource: str | None = None
    cited_case_ids: list[str] = Field(default_factory=list)
    evidence_note: str | None = None
    verification_status: str
    reviewer_name: str | None = None
    reviewer_notes: str | None = None
    verified_at: datetime | None = None


class ComparisonSummary(BaseModel):
    baseline_item_count: int
    adaptive_item_count: int
    resource_analysis_item_count: int = 0
    memory_derived_item_count: int
    continuity_item_count: int
    filtered_irrelevant_count: int = 0
    filtered_irrelevant_refs: list[str] = Field(default_factory=list)
    recalled_case_ids: list[str] = Field(default_factory=list)
    missed_by_baseline: list[str] = Field(default_factory=list)
    missed_by_baseline_resource: list[str] = Field(default_factory=list)
    missed_by_baseline_memory: list[str] = Field(default_factory=list)
    hindsight_execution_mode: str
    latency_ms: int = 0


class RecalledPrecedentSummary(BaseModel):
    id: str | None = None
    case_id: str | None = None
    text: str
    memory_type: str | None = None


# ---------------------------------------------------------------------------
# M02-M05: Exit Case, Verification, Learning Feedback & Assurance Report
# ---------------------------------------------------------------------------


class ExitCaseCreate(BaseModel):
    case_code: str = Field(..., min_length=2, max_length=64)
    employee_id: int
    exit_type: ExitType = "VOLUNTARY_RESIGNATION"
    target_exit_date: date
    initiated_by: str = Field(..., min_length=2, max_length=160)
    notes: str | None = Field(default=None, max_length=1500)

    @field_validator("case_code")
    @classmethod
    def check_case_code(cls, value: str) -> str:
        return _validate_code(value, "case_code")


class AssessExitCaseRequest(BaseModel):
    memory_enabled: bool = True
    recall_budget: Literal["low", "mid", "high"] = "mid"


class ChecklistItemVerifyRequest(BaseModel):
    verification_status: ItemVerificationStatus
    reviewer_name: str = Field(..., min_length=2, max_length=160)
    reviewer_notes: str | None = Field(default=None, max_length=1500)


class ReviewerFeedbackCreate(BaseModel):
    lesson_case_id: str = Field(..., min_length=2, max_length=64)
    affected_resource: str = Field(..., min_length=2, max_length=160)
    failure_description: str = Field(..., min_length=10, max_length=2000)
    root_cause: str | None = Field(default=None, max_length=1500)
    corrective_action: str = Field(..., min_length=5, max_length=1500)
    verified_outcome: str = Field(..., min_length=5, max_length=1500)
    verification_status: FeedbackVerificationStatus = "VERIFIED"
    reviewer_name: str = Field(..., min_length=2, max_length=160)
    retain_to_memory: bool = True

    @field_validator("lesson_case_id")
    @classmethod
    def check_lesson_id(cls, value: str) -> str:
        return _validate_code(value, "lesson_case_id")


class ReviewerFeedbackRead(BaseModel):
    id: int
    exit_case_id: int
    lesson_case_id: str
    affected_resource: str
    failure_description: str
    root_cause: str | None = None
    corrective_action: str
    verified_outcome: str
    verification_status: str
    reviewer_name: str
    retained_in_hindsight: bool
    hindsight_document_id: str | None = None
    hindsight_execution_mode: str | None = None
    created_at: datetime


class ReviewerFeedbackSubmitResponse(BaseModel):
    feedback: ReviewerFeedbackRead
    exit_case: ExitCaseDetail


class ExitCaseCloseRequest(BaseModel):
    reviewer_name: str = Field(..., min_length=2, max_length=160)
    sign_off_notes: str | None = Field(default=None, max_length=1500)


class ExitCaseSummary(BaseModel):
    id: int
    case_code: str
    employee_id: int
    employee_code: str
    employee_name: str
    employee_role: str
    department: str
    exit_type: str
    target_exit_date: date
    status: str
    risk_score: int
    risk_score_methodology: str = (
        "Heuristic Index (0-100, non-probabilistic): weighted sum of exit urgency, "
        "non-SSO credential exposure, sole-owner continuity criticality, and "
        "relevant recalled Hindsight precedents."
    )
    risk_level: str
    recalled_case_refs: list[str] = Field(default_factory=list)
    checklist_total: int
    checklist_verified: int
    feedback_count: int
    assessed_at: datetime | None = None
    created_at: datetime


class ExitCaseDetail(BaseModel):
    id: int
    case_code: str
    employee: EmployeeRead
    exit_type: str
    target_exit_date: date
    status: str
    initiated_by: str
    notes: str | None = None
    risk_score: int
    risk_score_methodology: str = (
        "Heuristic Index (0-100, non-probabilistic): weighted sum of exit urgency, "
        "non-SSO credential exposure, sole-owner continuity criticality, and "
        "relevant recalled Hindsight precedents."
    )
    risk_level: str
    reasoning_mode: str | None = None
    memory_enabled_summary: str | None = None
    recalled_case_refs: list[str] = Field(default_factory=list)
    recalled_memories: list[RecalledPrecedentSummary] = Field(default_factory=list)
    risk_findings: list[RiskFinding] = Field(default_factory=list)
    baseline_checklist: list[BaselineChecklistItem] = Field(default_factory=list)
    comparison_summary: ComparisonSummary | None = None
    checklist_items: list[ChecklistItemRead] = Field(default_factory=list)
    feedback_entries: list[ReviewerFeedbackRead] = Field(default_factory=list)
    dependency_graph: DependencyGraphResponse
    assessed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ExitAssuranceReport(BaseModel):
    exit_case_id: int
    case_code: str
    generated_at: datetime
    assurance_status: Literal["ASSURED", "ACTION_REQUIRED"]
    employee_name: str
    employee_role: str
    department: str
    exit_type: str
    case_status: str
    risk_score: int
    risk_score_methodology: str = (
        "Heuristic Index (0-100, non-probabilistic): weighted sum of exit urgency, "
        "non-SSO credential exposure, sole-owner continuity criticality, and "
        "relevant recalled Hindsight precedents."
    )
    risk_level: str
    reasoning_mode: str | None = None
    checklist_summary: dict[str, int]
    recalled_case_refs: list[str]
    risk_findings: list[RiskFinding]
    verified_controls: list[ChecklistItemRead]
    outstanding_controls: list[ChecklistItemRead]
    retained_lessons: list[ReviewerFeedbackRead]
    comparison_summary: ComparisonSummary | None = None
    markdown_report: str


class TwoCaseLearningComparison(BaseModel):
    case_one_code: str
    case_two_code: str
    case_one_status: str
    case_two_status: str
    case_one_recalled_refs: list[str]
    case_two_recalled_refs: list[str]
    newly_learned_refs_in_case_two: list[str]
    case_one_memory_items: int
    case_two_memory_items: int
    newly_added_titles_in_case_two: list[str]
    feedback_lessons_retained: list[str]
    learning_verified: bool
    summary: str


class ControlledEvaluationModeMetrics(BaseModel):
    memory_enabled: bool
    total_controls: int
    baseline_controls: int
    resource_analysis_controls: int
    memory_derived_controls: int
    filtered_irrelevant_count: int
    expected_controls_matched: int
    expected_controls_total: int
    relevant_control_coverage: float
    missed_expected_controls: list[str]
    historical_reference_accuracy: float
    unnecessary_recommendations: int
    latency_ms: int
    recalled_case_ids: list[str]


class ControlledEvaluationPair(BaseModel):
    scenario_id: str
    scenario_title: str
    employee_role: str
    department: str
    expected_case_ids: list[str]
    irrelevant_case_ids_injected: list[str]
    memory_disabled: ControlledEvaluationModeMetrics
    memory_enabled: ControlledEvaluationModeMetrics


class ControlledEvaluationReport(BaseModel):
    evaluated_at: datetime
    execution_mode: str
    scenarios: list[ControlledEvaluationPair]
    notes: list[str]
