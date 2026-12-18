"""Health check response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DatabaseHealth(BaseModel):
    """SQLite database operational state."""

    status: Literal["ok", "unavailable"]
    engine: str


class ProviderIntegrationStatus(BaseModel):
    """External AI/memory provider readiness state (non-secret)."""

    status: str = Field(..., description="Lifecycle stage of provider integration.")
    configured: bool = Field(..., description="Whether non-placeholder env config is present.")
    connected: bool = Field(
        ...,
        description="Whether live provider connectivity is active in the current milestone.",
    )


class IntegrationsHealth(BaseModel):
    """External integrations readiness summary."""

    hindsight: ProviderIntegrationStatus
    groq: ProviderIntegrationStatus


class HealthResponse(BaseModel):
    """Canonical GET /health response payload."""

    status: Literal["ok", "degraded"]
    service: str
    version: str
    milestone: str
    environment: str
    timestamp: datetime
    database: DatabaseHealth
    integrations: IntegrationsHealth

