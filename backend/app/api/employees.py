"""M02 Employee profile & asset management endpoints (FR-01)."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db_session
from app.schemas.offboarding import EmployeeCreate, EmployeeRead, SystemAssetCreate
from app.services import exit_service

router = APIRouter(prefix="/api/employees", tags=["Employees"])


def get_session(request: Request) -> Generator[Session, None, None]:
    yield from get_db_session(request.app.state.db_session_factory)


@router.get("", response_model=list[EmployeeRead], summary="List synthetic employee profiles")
def list_employees(session: Session = Depends(get_session)) -> list[EmployeeRead]:
    return exit_service.list_employees(session)


@router.post("", response_model=EmployeeRead, status_code=201, summary="Create synthetic employee profile")
def create_employee(
    payload: EmployeeCreate,
    session: Session = Depends(get_session),
) -> EmployeeRead:
    return exit_service.create_employee(session, payload)


@router.get("/{employee_id}", response_model=EmployeeRead, summary="Get synthetic employee details")
def get_employee(
    employee_id: int,
    session: Session = Depends(get_session),
) -> EmployeeRead:
    return exit_service.get_employee(session, employee_id)


@router.post(
    "/{employee_id}/assets",
    response_model=EmployeeRead,
    status_code=201,
    summary="Attach a system/credential/dependency asset to an employee",
)
def add_employee_asset(
    employee_id: int,
    payload: SystemAssetCreate,
    session: Session = Depends(get_session),
) -> EmployeeRead:
    return exit_service.add_employee_asset(session, employee_id, payload)

