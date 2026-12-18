"""Health and foundation readiness endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Request

from app.core.config import Settings
from app.core.database import check_database_health
from app.schemas.health import (
    DatabaseHealth,
    HealthResponse,
    IntegrationsHealth,
    ProviderIntegrationStatus,
)

router = APIRouter(tags=["System"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Verify backend service, SQLite foundation, and integration gate health",
)
def get_health(request: Request) -> HealthResponse:
    """Return actual runtime health without exposing secrets or fabricating provider status."""
    settings: Settings = request.app.state.settings
    db_ok, dialect = check_database_health(request.app.state.db_engine)
    hindsight_connected = bool(getattr(request.app.state, "hindsight_connected", False))

    if hindsight_connected:
        hindsight_stage = "connected_m01"
    elif settings.hindsight_configured:
        hindsight_stage = "configured_m01"
    else:
        hindsight_stage = "unconfigured_m01"

    return HealthResponse(
        status="ok" if db_ok else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        milestone=settings.milestone,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
        database=DatabaseHealth(
            status="ok" if db_ok else "unavailable",
            engine=dialect,
        ),
        integrations=IntegrationsHealth(
            hindsight=ProviderIntegrationStatus(
                status=hindsight_stage,
                configured=settings.hindsight_configured,
                connected=hindsight_connected,
            ),
            groq=ProviderIntegrationStatus(
                status="configured_m04" if settings.groq_configured else "unconfigured_m04",
                configured=settings.groq_configured,
                connected=False,
            ),
        ),
    )
