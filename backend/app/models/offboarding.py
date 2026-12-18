"""SQLAlchemy 2.0 ORM models for M02-M05 employees, assets, exit cases, checklists, and feedback."""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Employee(Base):
    """Synthetic employee profile with role, clearance tier, and system ownership."""

    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    clearance_tier: Mapped[str] = mapped_column(String(32), default="STANDARD", nullable=False)
    employment_type: Mapped[str] = mapped_column(String(32), default="FULL_TIME", nullable=False)
    manager_name: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    assets: Mapped[list[SystemAsset]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
        order_by="SystemAsset.id",
    )
    exit_cases: Mapped[list[ExitCase]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
        order_by="ExitCase.id",
    )


class SystemAsset(Base):
    """System, credential, or service dependency owned or accessed by an employee."""

    __tablename__ = "system_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    system_name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    auth_type: Mapped[str] = mapped_column(String(64), nullable=False)
    access_level: Mapped[str] = mapped_column(String(64), default="WRITE", nullable=False)
    is_sole_owner: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    continuity_criticality: Mapped[str] = mapped_column(String(32), default="LOW", nullable=False)
    downstream_dependency: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    employee: Mapped[Employee] = relationship(back_populates="assets")


class ExitCase(Base):
    """Employee offboarding assurance case across M02-M05 lifecycle."""

    __tablename__ = "exit_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    exit_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_exit_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="OPEN", nullable=False)
    initiated_by: Mapped[str] = mapped_column(String(160), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # M03-M04 Risk & Adaptive Assurance Assessment State
    risk_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), default="UNASSESSED", nullable=False)
    reasoning_mode: Mapped[str | None] = mapped_column(String(64), nullable=True)
    memory_enabled_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    recalled_case_refs_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    recalled_memories_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    risk_findings_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    baseline_checklist_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    comparison_summary_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    assessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )

    employee: Mapped[Employee] = relationship(back_populates="exit_cases")
    checklist_items: Mapped[list[ChecklistItem]] = relationship(
        back_populates="exit_case",
        cascade="all, delete-orphan",
        order_by="ChecklistItem.step_order, ChecklistItem.id",
    )
    feedback_entries: Mapped[list[ReviewerFeedback]] = relationship(
        back_populates="exit_case",
        cascade="all, delete-orphan",
        order_by="ReviewerFeedback.id",
    )


class ChecklistItem(Base):
    """Individual offboarding verification or continuity handoff action item."""

    __tablename__ = "checklist_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exit_case_id: Mapped[int] = mapped_column(
        ForeignKey("exit_cases.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    phase: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(32), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    affected_resource: Mapped[str | None] = mapped_column(String(160), nullable=True)
    cited_case_ids_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    evidence_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    verification_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    reviewer_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    exit_case: Mapped[ExitCase] = relationship(back_populates="checklist_items")


class ReviewerFeedback(Base):
    """Human-verified post-audit finding retained into Hindsight for continuous learning."""

    __tablename__ = "reviewer_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exit_case_id: Mapped[int] = mapped_column(
        ForeignKey("exit_cases.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    lesson_case_id: Mapped[str] = mapped_column(String(64), nullable=False)
    affected_resource: Mapped[str] = mapped_column(String(160), nullable=False)
    failure_description: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrective_action: Mapped[str] = mapped_column(Text, nullable=False)
    verified_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_name: Mapped[str] = mapped_column(String(160), nullable=False)

    retained_in_hindsight: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hindsight_document_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    hindsight_execution_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    exit_case: Mapped[ExitCase] = relationship(back_populates="feedback_entries")

