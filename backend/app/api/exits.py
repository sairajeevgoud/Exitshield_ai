"""M02-M05 Exit case lifecycle, risk assessment, checklist verification, learning & reports."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db_session
from app.memory.adapter import HindsightMemoryAdapter
from app.schemas.offboarding import (
    AssessExitCaseRequest,
    ChecklistItemVerifyRequest,
    DependencyGraphResponse,
    ExitAssuranceReport,
    ExitCaseCloseRequest,
    ExitCaseCreate,
    ExitCaseDetail,
    ExitCaseSummary,
    ReviewerFeedbackCreate,
    ReviewerFeedbackSubmitResponse,
)
from app.services import exit_service

router = APIRouter(prefix="/api/exits", tags=["Exit Cases"])


def get_session(request: Request) -> Generator[Session, None, None]:
    yield from get_db_session(request.app.state.db_session_factory)


def get_memory_adapter(request: Request) -> HindsightMemoryAdapter:
    adapter: HindsightMemoryAdapter = request.app.state.memory_adapter
    return adapter


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


@router.get("", response_model=list[ExitCaseSummary], summary="List employee exit cases")
def list_exit_cases(session: Session = Depends(get_session)) -> list[ExitCaseSummary]:
    return exit_service.list_exit_cases(session)


@router.post("", response_model=ExitCaseDetail, status_code=201, summary="Create employee exit case")
def create_exit_case(
    payload: ExitCaseCreate,
    session: Session = Depends(get_session),
) -> ExitCaseDetail:
    return exit_service.create_exit_case(session, payload)


@router.get("/{case_id}", response_model=ExitCaseDetail, summary="Get exit case detail & checklist")
def get_exit_case(
    case_id: int,
    session: Session = Depends(get_session),
) -> ExitCaseDetail:
    return exit_service.get_exit_case_detail(session, case_id)


@router.get(
    "/{case_id}/graph",
    response_model=DependencyGraphResponse,
    summary="Get React Flow employee access & continuity dependency graph",
)
def get_exit_case_graph(
    case_id: int,
    session: Session = Depends(get_session),
) -> DependencyGraphResponse:
    return exit_service.get_exit_case_graph(session, case_id)


@router.post(
    "/{case_id}/assess",
    response_model=ExitCaseDetail,
    summary="Run M03-M04 risk analysis, adaptive checklist generation & memory comparison",
)
async def assess_exit_case(
    case_id: int,
    payload: AssessExitCaseRequest,
    request: Request,
    session: Session = Depends(get_session),
    adapter: HindsightMemoryAdapter = Depends(get_memory_adapter),
    settings: Settings = Depends(get_app_settings),
) -> ExitCaseDetail:
    detail = await exit_service.assess_exit_case(
        session,
        case_id=case_id,
        payload=payload,
        memory_adapter=adapter,
        settings=settings,
        request_id=_request_id(request),
    )
    if payload.memory_enabled and adapter.execution_mode == "live":
        request.app.state.hindsight_connected = True
    return detail


@router.patch(
    "/{case_id}/checklist/{item_id}",
    response_model=ExitCaseDetail,
    summary="Verify, flag, or waive an offboarding checklist item (M05 / FR-06)",
)
def verify_checklist_item(
    case_id: int,
    item_id: int,
    payload: ChecklistItemVerifyRequest,
    session: Session = Depends(get_session),
) -> ExitCaseDetail:
    return exit_service.verify_checklist_item(
        session,
        case_id=case_id,
        item_id=item_id,
        payload=payload,
    )


@router.post(
    "/{case_id}/feedback",
    response_model=ReviewerFeedbackSubmitResponse,
    summary="Submit human reviewer discovery and retain verified lesson in Hindsight (M05 / FR-07)",
)
async def submit_feedback(
    case_id: int,
    payload: ReviewerFeedbackCreate,
    request: Request,
    session: Session = Depends(get_session),
    adapter: HindsightMemoryAdapter = Depends(get_memory_adapter),
) -> ReviewerFeedbackSubmitResponse:
    feedback, detail = await exit_service.submit_reviewer_feedback(
        session,
        case_id=case_id,
        payload=payload,
        memory_adapter=adapter,
        request_id=_request_id(request),
    )
    if feedback.retained_in_hindsight and adapter.execution_mode == "live":
        request.app.state.hindsight_connected = True
    return ReviewerFeedbackSubmitResponse(feedback=feedback, exit_case=detail)


@router.post(
    "/{case_id}/close",
    response_model=ExitCaseDetail,
    summary="Sign off and close an assessed, verified exit case",
)
def close_exit_case(
    case_id: int,
    payload: ExitCaseCloseRequest,
    session: Session = Depends(get_session),
) -> ExitCaseDetail:
    return exit_service.close_exit_case(session, case_id=case_id, payload=payload)


@router.get(
    "/{case_id}/report",
    response_model=ExitAssuranceReport,
    summary="Generate evidence-based exit assurance compliance report (FR-10)",
)
def get_exit_assurance_report(
    case_id: int,
    session: Session = Depends(get_session),
) -> ExitAssuranceReport:
    return exit_service.generate_exit_assurance_report(session, case_id)
