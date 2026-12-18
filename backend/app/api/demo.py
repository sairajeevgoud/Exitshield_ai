"""Synthetic two-case learning demonstration seed/reset/comparison & evaluation endpoints."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db_session
from app.core.errors import AppError
from app.schemas.offboarding import (
    ControlledEvaluationReport,
    TwoCaseLearningComparison,
)
from app.services import evaluation_service, exit_service
from app.services.seed_service import (
    reset_two_case_demo_state,
    seed_synthetic_demo_data,
)

router = APIRouter(prefix="/api/demo", tags=["Demo Scenario"])

_ALLOWED_DEMO_ENVS = {"development", "dev", "local", "test"}


def get_session(request: Request) -> Generator[Session, None, None]:
    yield from get_db_session(request.app.state.db_session_factory)


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


@router.post("/seed", summary="Seed synthetic employees and two-case demo if empty")
def seed_demo(
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, int]:
    if settings.app_env.lower() not in _ALLOWED_DEMO_ENVS:
        raise AppError(
            "Synthetic demo seeding is restricted to development/test environments.",
            status_code=403,
            code="DEMO_SEED_FORBIDDEN",
        )
    return seed_synthetic_demo_data(session)


@router.post(
    "/reset",
    summary="Reset CASE-001 and CASE-002 local SQLite state back to OPEN (synthetic dev only; preserves Hindsight memory)",
)
def reset_demo(
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, int]:
    if settings.app_env.lower() not in _ALLOWED_DEMO_ENVS:
        raise AppError(
            "Demo reset is strictly restricted to synthetic development/test environments.",
            status_code=403,
            code="DEMO_RESET_FORBIDDEN",
        )
    return reset_two_case_demo_state(session)


@router.get(
    "/two-case-summary",
    response_model=TwoCaseLearningComparison,
    summary="Compare Case 1 vs. Case 2 learning outcomes from real Hindsight memory",
)
def get_two_case_summary(
    session: Session = Depends(get_session),
) -> TwoCaseLearningComparison:
    return exit_service.get_two_case_learning_comparison(session)


@router.get(
    "/evaluation",
    response_model=ControlledEvaluationReport,
    summary="Run controlled M07 evaluation (Memory-Disabled vs. Memory-Enabled + irrelevant memory filter)",
)
async def get_controlled_evaluation(
    settings: Settings = Depends(get_app_settings),
) -> ControlledEvaluationReport:
    return await evaluation_service.run_controlled_evaluation(settings)
