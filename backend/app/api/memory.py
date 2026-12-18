"""Application-owned Hindsight persistent memory endpoints (M01-D)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.memory.adapter import HindsightMemoryAdapter
from app.schemas.memory import (
    MemoryStatusResponse,
    OffboardingExperience,
    RecallMemoryRequest,
    RecallMemoryResponse,
    ReflectMemoryRequest,
    ReflectMemoryResponse,
    RetainMemoryResponse,
)

router = APIRouter(prefix="/api/memory", tags=["Memory"])


def get_memory_adapter(request: Request) -> HindsightMemoryAdapter:
    """FastAPI dependency returning the configured HindsightMemoryAdapter."""
    adapter: HindsightMemoryAdapter = request.app.state.memory_adapter
    return adapter


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def _record_live_connectivity(request: Request, adapter: HindsightMemoryAdapter, ok: bool) -> None:
    if adapter.execution_mode == "live":
        request.app.state.hindsight_connected = ok


@router.get(
    "/status",
    response_model=MemoryStatusResponse,
    summary="Check Hindsight memory configuration, reachability, and bank readiness",
)
async def get_memory_status(
    request: Request,
    adapter: HindsightMemoryAdapter = Depends(get_memory_adapter),
) -> MemoryStatusResponse:
    result = await adapter.check_status(request_id=_request_id(request))
    _record_live_connectivity(
        request,
        adapter,
        ok=(result.execution_status == "ok" and result.reachable and result.bank_verified),
    )
    return result


@router.post(
    "/retain",
    response_model=RetainMemoryResponse,
    summary="Retain a verified synthetic historical offboarding experience",
)
async def retain_memory(
    payload: OffboardingExperience,
    request: Request,
    adapter: HindsightMemoryAdapter = Depends(get_memory_adapter),
) -> RetainMemoryResponse:
    result = await adapter.retain_experience(payload, request_id=_request_id(request))
    _record_live_connectivity(request, adapter, ok=True)
    return result


@router.post(
    "/recall",
    response_model=RecallMemoryResponse,
    summary="Recall relevant historical offboarding failures and precedents",
)
async def recall_memory(
    payload: RecallMemoryRequest,
    request: Request,
    adapter: HindsightMemoryAdapter = Depends(get_memory_adapter),
) -> RecallMemoryResponse:
    result = await adapter.recall_experiences(payload, request_id=_request_id(request))
    _record_live_connectivity(request, adapter, ok=True)
    return result


@router.post(
    "/reflect",
    response_model=ReflectMemoryResponse,
    summary="Reflect on retained historical offboarding lessons to guide assurance checks",
)
async def reflect_memory(
    payload: ReflectMemoryRequest,
    request: Request,
    adapter: HindsightMemoryAdapter = Depends(get_memory_adapter),
) -> ReflectMemoryResponse:
    result = await adapter.reflect_experiences(payload, request_id=_request_id(request))
    _record_live_connectivity(request, adapter, ok=True)
    return result

