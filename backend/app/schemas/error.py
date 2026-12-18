"""Standardized API error schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Consistent error payload returned by all error handlers."""

    code: str = Field(..., description="Machine-readable error identifier.")
    message: str = Field(..., description="Human-readable error summary.")
    request_id: str = Field(..., description="Correlation request ID.")
    details: list[dict[str, Any]] | None = Field(
        default=None,
        description="Optional structured validation or diagnostic details.",
    )


class ErrorResponse(BaseModel):
    """Top-level error envelope."""

    error: ErrorDetail

