"""Idempotent synthetic demo seed and reset service for M02-M05."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.offboarding import (
    ChecklistItem,
    Employee,
    ExitCase,
    ReviewerFeedback,
    SystemAsset,
)


def seed_synthetic_demo_data(session: Session) -> dict[str, int]:
    """Ensure synthetic employees and the two-case learning demo exist in SQLite."""
    existing_employees = session.scalars(select(Employee)).all()
    if existing_employees:
        existing_cases = session.scalars(select(ExitCase)).all()
        return {
            "employees_created": 0,
            "cases_created": 0,
            "total_employees": len(existing_employees),
            "total_cases": len(existing_cases),
        }

    emp1 = Employee(
        employee_code="EMP-SYN-01",
        full_name="Aarav Mehta (Synthetic)",
        email="aarav.mehta@nexagrid.example",
        role="Software Engineer",
        department="Engineering",
        clearance_tier="ELEVATED",
        employment_type="FULL_TIME",
        manager_name="Vikram Kulkarni (Synthetic)",
        status="OFFBOARDING",
        assets=[
            SystemAsset(
                system_name="Corporate Email & Identity SSO",
                category="IDENTITY_SSO",
                auth_type="SSO",
                access_level="WRITE",
                is_sole_owner=False,
                continuity_criticality="LOW",
                downstream_dependency="Corporate Communications",
            ),
            SystemAsset(
                system_name="Corporate VPN",
                category="IDENTITY_SSO",
                auth_type="SSO",
                access_level="WRITE",
                is_sole_owner=False,
                continuity_criticality="LOW",
                downstream_dependency="Internal Network Access",
            ),
            SystemAsset(
                system_name="Source code repository",
                category="SOURCE_CODE",
                auth_type="SSH_DEPLOY_KEY",
                access_level="ADMIN",
                is_sole_owner=False,
                continuity_criticality="MEDIUM",
                downstream_dependency="CI/CD Release Pipeline",
                notes="Uses personal SSH key and repository PAT outside central SSO.",
            ),
            SystemAsset(
                system_name="Nightly Billing ETL Pipeline (Airflow DAG)",
                category="DATA_PIPELINE",
                auth_type="SERVICE_PRINCIPAL",
                access_level="OWNER",
                is_sole_owner=True,
                continuity_criticality="CRITICAL",
                downstream_dependency="Nightly Revenue Reconciliation",
                notes="Sole maintainer of scheduled billing reconciliation DAG.",
            ),
            SystemAsset(
                system_name="Staging Alerting Webhook",
                category="SAAS_WEBHOOK",
                auth_type="NON_SSO_CREDENTIAL",
                access_level="ADMIN",
                is_sole_owner=False,
                continuity_criticality="MEDIUM",
                downstream_dependency="Staging Incident Alerts",
                notes="Webhook integration configured directly inside workspace settings.",
            ),
        ],
    )

    emp2 = Employee(
        employee_code="EMP-SYN-02",
        full_name="Maya Rao (Synthetic)",
        email="maya.rao@nexagrid.example",
        role="Software Engineer",
        department="Engineering",
        clearance_tier="ELEVATED",
        employment_type="FULL_TIME",
        manager_name="Vikram Kulkarni (Synthetic)",
        status="OFFBOARDING",
        assets=[
            SystemAsset(
                system_name="Corporate Email & Identity SSO",
                category="IDENTITY_SSO",
                auth_type="SSO",
                access_level="WRITE",
                is_sole_owner=False,
                continuity_criticality="LOW",
                downstream_dependency="Corporate Communications",
            ),
            SystemAsset(
                system_name="Corporate VPN",
                category="IDENTITY_SSO",
                auth_type="SSO",
                access_level="WRITE",
                is_sole_owner=False,
                continuity_criticality="LOW",
                downstream_dependency="Internal Network Access",
            ),
            SystemAsset(
                system_name="Source code repository",
                category="SOURCE_CODE",
                auth_type="SSH_DEPLOY_KEY",
                access_level="WRITE",
                is_sole_owner=False,
                continuity_criticality="MEDIUM",
                downstream_dependency="Backend Build Pipeline",
            ),
            SystemAsset(
                system_name="Staging Alerting Webhook",
                category="SAAS_WEBHOOK",
                auth_type="NON_SSO_CREDENTIAL",
                access_level="ADMIN",
                is_sole_owner=False,
                continuity_criticality="HIGH",
                downstream_dependency="Staging Alert Routing",
            ),
            SystemAsset(
                system_name="Terraform Cloud Workspace",
                category="CLOUD_INFRA",
                auth_type="NON_SSO_CREDENTIAL",
                access_level="ADMIN",
                is_sole_owner=True,
                continuity_criticality="HIGH",
                downstream_dependency="Staging Infrastructure Provisioning",
            ),
        ],
    )

    emp3 = Employee(
        employee_code="EMP-SYN-03",
        full_name="Priya Nair (Synthetic)",
        email="priya.nair@nexagrid.example",
        role="Finance Operations Analyst",
        department="Finance",
        clearance_tier="STANDARD",
        employment_type="FULL_TIME",
        manager_name="Ananya Sen (Synthetic)",
        status="ACTIVE",
        assets=[
            SystemAsset(
                system_name="Corporate Email & Identity SSO",
                category="IDENTITY_SSO",
                auth_type="SSO",
                access_level="WRITE",
                is_sole_owner=False,
                continuity_criticality="LOW",
            ),
            SystemAsset(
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

    session.add_all([emp1, emp2, emp3])
    session.flush()

    today = date.today()
    case1 = ExitCase(
        case_code="CASE-001",
        employee_id=emp1.id,
        exit_type="URGENT_TERMINATION",
        target_exit_date=today + timedelta(days=1),
        status="OPEN",
        initiated_by="Rohan Verma (Synthetic Security Ops)",
        notes="Case 1 of Two-Case Learning Demo: assesses Engineer exit before new webhook lesson is retained.",
    )
    case2 = ExitCase(
        case_code="CASE-002",
        employee_id=emp2.id,
        exit_type="VOLUNTARY_RESIGNATION",
        target_exit_date=today + timedelta(days=7),
        status="OPEN",
        initiated_by="Rohan Verma (Synthetic Security Ops)",
        notes="Case 2 of Two-Case Learning Demo: assessed after Case 1 feedback is retained in Hindsight.",
    )
    session.add_all([case1, case2])
    session.commit()

    return {
        "employees_created": 3,
        "cases_created": 2,
        "total_employees": 3,
        "total_cases": 2,
    }


def reset_two_case_demo_state(session: Session) -> dict[str, int]:
    """Reset CASE-001 and CASE-002 local SQLite assessment state back to OPEN."""
    for code in ("CASE-001", "CASE-002"):
        exit_case = session.scalar(select(ExitCase).where(ExitCase.case_code == code))
        if exit_case is None:
            continue
        session.query(ChecklistItem).filter(ChecklistItem.exit_case_id == exit_case.id).delete()
        session.query(ReviewerFeedback).filter(
            ReviewerFeedback.exit_case_id == exit_case.id
        ).delete()
        exit_case.status = "OPEN"
        exit_case.risk_score = 0
        exit_case.risk_level = "UNASSESSED"
        exit_case.reasoning_mode = None
        exit_case.memory_enabled_summary = None
        exit_case.recalled_case_refs_json = "[]"
        exit_case.recalled_memories_json = "[]"
        exit_case.risk_findings_json = "[]"
        exit_case.baseline_checklist_json = "[]"
        exit_case.comparison_summary_json = "{}"
        exit_case.assessed_at = None

    session.commit()
    return seed_synthetic_demo_data(session)

