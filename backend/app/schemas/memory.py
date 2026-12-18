"""Validated schemas for M01 offboarding experiences and memory API endpoints."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, field_validator

CASE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,63}$")

VerificationStatus = Literal["VERIFIED", "UNVERIFIED", "PENDING", "REJECTED"]
ExecutionMode = Literal["live", "mock", "unconfigured"]
MemoryBudget = Literal["low", "mid", "high"]


class OffboardingExperience(BaseModel):
    """Structured synthetic historical offboarding lesson (M01-C)."""

    case_id: str = Field(
        ...,
        min_length=2,
        max_length=64,
        description="Unique synthetic historical case ID (e.g., EXIT-001).",
    )
    employee_role: str = Field(
        ...,
        min_length=2,
        max_length=120,
        description="Departing employee role (e.g., Software Engineer).",
    )
    department: str = Field(
        ...,
        min_length=2,
        max_length=120,
        description="Organizational department (e.g., Engineering).",
    )
    affected_resource: str = Field(
        ...,
        min_length=2,
        max_length=160,
        description="Affected application, credential class, or infrastructure resource.",
    )
    failure_description: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="What went wrong or was missed during offboarding.",
    )
    root_cause: str | None = Field(
        default=None,
        max_length=1500,
        description="Verified root cause of the offboarding gap, when established.",
    )
    corrective_action: str = Field(
        ...,
        min_length=5,
        max_length=1500,
        description="Action taken by reviewers to remediate the gap.",
    )
    verification_status: VerificationStatus = Field(
        ...,
        description="Only VERIFIED experiences may be retained in organizational memory.",
    )
    verified_outcome: str = Field(
        ...,
        min_length=5,
        max_length=1500,
        description="Confirmed outcome following remediation and audit sign-off.",
    )
    event_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp of the verified historical offboarding event.",
    )

    @field_validator("case_id")
    @classmethod
    def validate_case_id(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not CASE_ID_PATTERN.match(cleaned):
            raise ValueError(
                "case_id must be 2-64 alphanumeric characters (hyphens/underscores allowed)."
            )
        return cleaned

    @field_validator(
        "employee_role",
        "department",
        "affected_resource",
        "failure_description",
        "corrective_action",
        "verified_outcome",
    )
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("root_cause")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class RetainMemoryResponse(BaseModel):
    """Response contract for POST /api/memory/retain."""

    request_id: str
    operation: Literal["retain"] = "retain"
    execution_status: Literal["retained", "duplicate_skipped"] = "retained"
    execution_mode: Literal["live", "mock"]
    bank_id: str
    case_id: str
    document_id: str
    items_count: int
    redactions_applied: bool
    deduplicated: bool = False
    case_references: list[str]
    retained_at: datetime


class RecallMemoryRequest(BaseModel):
    """Request contract for POST /api/memory/recall."""

    query: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Natural-language recall query for historical offboarding precedents.",
    )
    role: str | None = Field(default=None, max_length=120)
    department: str | None = Field(default=None, max_length=120)
    max_results: int = Field(default=10, ge=1, le=25)
    budget: MemoryBudget = Field(default="mid")

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("query must contain at least 3 non-whitespace characters.")
        return cleaned


class RecalledMemoryItem(BaseModel):
    """Single recalled memory fact/observation returned from Hindsight."""

    id: str | None = None
    text: str
    memory_type: str | None = None
    case_id: str | None = None
    document_id: str | None = None
    context: str | None = None
    tags: list[str] = Field(default_factory=list)


class RecallMemoryResponse(BaseModel):
    """Response contract for POST /api/memory/recall."""

    request_id: str
    operation: Literal["recall"] = "recall"
    execution_status: Literal["completed", "empty"]
    execution_mode: Literal["live", "mock"]
    bank_id: str
    query: str
    total_results: int
    case_references: list[str]
    results: list[RecalledMemoryItem]


class ReflectMemoryRequest(BaseModel):
    """Request contract for POST /api/memory/reflect."""

    query: str = Field(
        ...,
        min_length=5,
        max_length=1200,
        description="Analytical reflection prompt over retained offboarding history.",
    )
    role: str | None = Field(default=None, max_length=120)
    department: str | None = Field(default=None, max_length=120)
    context: str | None = Field(default=None, max_length=1000)
    budget: MemoryBudget = Field(default="low")

    @field_validator("query")
    @classmethod
    def validate_reflect_query(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("query must contain at least 5 non-whitespace characters.")
        return cleaned


class ReflectMemoryResponse(BaseModel):
    """Response contract for POST /api/memory/reflect."""

    request_id: str
    operation: Literal["reflect"] = "reflect"
    execution_status: Literal["completed", "empty"]
    execution_mode: Literal["live", "mock"]
    bank_id: str
    query: str
    reflection: str
    supporting_facts_count: int
    case_references: list[str]


class MemoryStatusResponse(BaseModel):
    """Response contract for GET /api/memory/status."""

    request_id: str
    operation: Literal["status"] = "status"
    execution_status: Literal["ok", "unconfigured", "unavailable", "auth_failed"]
    execution_mode: ExecutionMode
    provider: Literal["hindsight"] = "hindsight"
    sdk_version: str
    api_url: str
    bank_id: str
    configured: bool
    reachable: bool
    bank_verified: bool
    provider_api_version: str | None = None
    message: str

