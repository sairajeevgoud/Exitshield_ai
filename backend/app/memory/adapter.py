"""Hindsight persistent memory adapter with DI, retries, timeouts, and error normalization."""

from __future__ import annotations

import asyncio
import hashlib
import importlib.metadata
import logging
import re
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any, Literal, Protocol

import aiohttp
from hindsight_client import Hindsight
from hindsight_client_api.exceptions import (
    ApiException,
    BadRequestException,
    ForbiddenException,
    NotFoundException,
    ServiceException,
    UnauthorizedException,
)

from app.core.config import Settings
from app.core.logging import redact_sensitive_text
from app.memory.exceptions import (
    MemoryAuthenticationError,
    MemoryInvalidResponseError,
    MemoryNotConfiguredError,
    MemoryRateLimitError,
    MemoryServiceUnavailableError,
    MemoryTimeoutError,
    UnverifiedExperienceError,
)
from app.memory.sanitization import sanitize_memory_text
from app.schemas.memory import (
    MemoryStatusResponse,
    OffboardingExperience,
    RecalledMemoryItem,
    RecallMemoryRequest,
    RecallMemoryResponse,
    ReflectMemoryRequest,
    ReflectMemoryResponse,
    RetainMemoryResponse,
)

logger = logging.getLogger("exitshield.memory")

CASE_REF_REGEX = re.compile(r"\b(EXIT-[A-Z0-9_-]{2,40})\b", re.IGNORECASE)

RETAIN_MISSION = (
    "Extract verified employee offboarding compliance lessons, preserving exact Case IDs "
    "(e.g., EXIT-001), employee role, department, affected resource, failure description, "
    "root cause, corrective action, and verified outcome without inventing unstated facts."
)

REFLECT_MISSION = (
    "Act as an evidence-grounded employee offboarding compliance assurance advisor. "
    "Synthesize lessons strictly from retained historical experiences, reference relevant "
    "Case IDs when available, and phrase preventive recommendations conditionally "
    "(e.g., 'verify when applicable' or 'check whether assigned') without asserting that "
    "a future employee holds a specific credential without current evidence."
)


def get_hindsight_sdk_version() -> str:
    """Return the installed hindsight-client package version."""
    try:
        return importlib.metadata.version("hindsight-client")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


class HindsightAsyncClientProtocol(Protocol):
    """Protocol implemented by hindsight_client.Hindsight and unit-test doubles."""

    async def aget_version(self) -> Any: ...

    async def acreate_bank(
        self,
        bank_id: str,
        *,
        retain_mission: str | None = None,
        reflect_mission: str | None = None,
    ) -> Any: ...

    async def aretain(
        self,
        bank_id: str,
        content: str,
        *,
        timestamp: datetime | str | None = None,
        context: str | None = None,
        document_id: str | None = None,
        metadata: dict[str, str] | None = None,
        tags: list[str] | None = None,
    ) -> Any: ...

    async def arecall(
        self,
        bank_id: str,
        query: str,
        *,
        budget: str = "mid",
    ) -> Any: ...

    async def areflect(
        self,
        bank_id: str,
        query: str,
        *,
        budget: str = "low",
        context: str | None = None,
        include_facts: bool = True,
    ) -> Any: ...

    async def aclose(self) -> Any: ...


def _extract_case_ids_from_item(
    *,
    text: str | None = None,
    document_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    tags: list[str] | None = None,
) -> list[str]:
    """Extract normalized historical case references from Hindsight metadata, tags, or text."""
    discovered: list[str] = []

    def _add(candidate: str | None) -> None:
        if not candidate:
            return
        normalized = candidate.strip().upper()
        if normalized and normalized not in discovered:
            discovered.append(normalized)

    if isinstance(metadata, dict) and isinstance(metadata.get("case_id"), str):
        _add(metadata["case_id"])

    if isinstance(document_id, str) and document_id.strip():
        _add(document_id)

    if isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str) and tag.lower().startswith("case:"):
                _add(tag.split(":", 1)[1])

    if isinstance(text, str):
        for match in CASE_REF_REGEX.findall(text):
            _add(match)

    return discovered


class HindsightMemoryAdapter:
    """Application adapter encapsulating all Hindsight Cloud memory interactions."""

    def __init__(
        self,
        settings: Settings,
        *,
        client: HindsightAsyncClientProtocol | None = None,
        max_retries: int = 2,
        retry_base_delay_seconds: float = 0.2,
    ) -> None:
        self._settings = settings
        self._injected_client = client
        self._live_client: Hindsight | None = None
        self._execution_mode: Literal["live", "mock"] = "mock" if client is not None else "live"
        self._max_retries = max(0, max_retries)
        self._retry_base_delay = max(0.0, retry_base_delay_seconds)
        self._bank_initialized = False
        self._retained_fingerprints: set[str] = set()

    @property
    def execution_mode(self) -> Literal["live", "mock"]:
        return self._execution_mode

    @property
    def bank_id(self) -> str:
        return self._settings.hindsight_bank_id

    @property
    def timeout_seconds(self) -> float:
        return self._settings.hindsight_timeout_seconds

    def _get_client(self) -> HindsightAsyncClientProtocol:
        if self._injected_client is not None:
            return self._injected_client
        if not self._settings.hindsight_configured:
            raise MemoryNotConfiguredError()
        if self._live_client is None:
            self._live_client = Hindsight(
                base_url=self._settings.hindsight_api_url,
                api_key=self._settings.hindsight_api_key.get_secret_value().strip(),
                timeout=self._settings.hindsight_timeout_seconds,
                user_agent=f"exitshield-ai/{self._settings.app_version}",
                # Adapter enforces deterministic bounded retry policy explicitly
                max_attempts=1,
            )
        return self._live_client

    async def aclose(self) -> None:
        """Close underlying live HTTP client sessions cleanly."""
        if self._live_client is not None:
            try:
                await self._live_client.aclose()
            except Exception:
                pass
            self._live_client = None

    def _sanitize_error_detail(self, exc: BaseException) -> str:
        raw = f"{type(exc).__name__}: {exc}"
        return redact_sensitive_text(raw, self._settings.sensitive_values())

    async def _execute(
        self,
        operation: str,
        call_factory: Callable[[], Awaitable[Any]],
        *,
        retryable: bool = True,
    ) -> Any:
        max_attempts = (1 + self._max_retries) if retryable else 1

        for attempt in range(1, max_attempts + 1):
            try:
                return await asyncio.wait_for(
                    call_factory(),
                    timeout=self._settings.hindsight_timeout_seconds,
                )
            except (MemoryNotConfiguredError, UnverifiedExperienceError, MemoryInvalidResponseError):
                raise
            except (UnauthorizedException, ForbiddenException) as exc:
                logger.warning(
                    "Hindsight authentication rejected during %s: %s",
                    operation,
                    self._sanitize_error_detail(exc),
                )
                raise MemoryAuthenticationError() from exc
            except (TimeoutError, asyncio.TimeoutError) as exc:
                if attempt < max_attempts:
                    await asyncio.sleep(self._retry_base_delay * attempt)
                    continue
                logger.warning(
                    "Hindsight %s timed out after %.1fs (%d attempt(s))",
                    operation,
                    self._settings.hindsight_timeout_seconds,
                    attempt,
                )
                raise MemoryTimeoutError(
                    f"Hindsight {operation} timed out after {self._settings.hindsight_timeout_seconds:.1f}s."
                ) from exc
            except ApiException as exc:
                status = getattr(exc, "status", None)
                if status in (401, 403):
                    logger.warning(
                        "Hindsight HTTP %s authentication error during %s",
                        status,
                        operation,
                    )
                    raise MemoryAuthenticationError() from exc
                if status == 429:
                    if attempt < max_attempts:
                        await asyncio.sleep(self._retry_base_delay * (2 ** (attempt - 1)))
                        continue
                    logger.warning("Hindsight rate limit (429) exceeded during %s", operation)
                    raise MemoryRateLimitError() from exc
                if isinstance(exc, BadRequestException) or status in (400, 422):
                    logger.warning(
                        "Hindsight rejected %s request (status=%s): %s",
                        operation,
                        status,
                        self._sanitize_error_detail(exc),
                    )
                    raise MemoryInvalidResponseError(
                        "Hindsight rejected the memory operation request parameters."
                    ) from exc
                if isinstance(exc, ServiceException) or (isinstance(status, int) and status >= 500):
                    if attempt < max_attempts:
                        await asyncio.sleep(self._retry_base_delay * (2 ** (attempt - 1)))
                        continue
                    logger.error(
                        "Hindsight 5xx failure during %s (status=%s): %s",
                        operation,
                        status,
                        self._sanitize_error_detail(exc),
                    )
                    raise MemoryServiceUnavailableError() from exc

                logger.error(
                    "Hindsight API error during %s (status=%s): %s",
                    operation,
                    status,
                    self._sanitize_error_detail(exc),
                )
                raise MemoryServiceUnavailableError() from exc
            except (aiohttp.ClientError, ConnectionError, OSError) as exc:
                if attempt < max_attempts:
                    await asyncio.sleep(self._retry_base_delay * (2 ** (attempt - 1)))
                    continue
                logger.error(
                    "Hindsight network error during %s: %s",
                    operation,
                    self._sanitize_error_detail(exc),
                )
                raise MemoryServiceUnavailableError() from exc

        raise MemoryServiceUnavailableError()  # pragma: no cover

    async def ensure_bank(self) -> None:
        """Create or verify the configured ExitShield AI demonstration memory bank."""
        client = self._get_client()
        bank_resp = await self._execute(
            "ensure_bank",
            lambda: client.acreate_bank(
                self.bank_id,
                retain_mission=RETAIN_MISSION,
                reflect_mission=REFLECT_MISSION,
            ),
            retryable=True,
        )
        if bank_resp is None or not getattr(bank_resp, "bank_id", None):
            raise MemoryInvalidResponseError(
                "Hindsight create_bank response did not include a valid bank_id."
            )
        self._bank_initialized = True

    async def check_status(self, *, request_id: str) -> MemoryStatusResponse:
        """Probe Hindsight configuration, reachability, and bank readiness safely."""
        sdk_version = get_hindsight_sdk_version()

        if self._injected_client is None and not self._settings.hindsight_configured:
            return MemoryStatusResponse(
                request_id=request_id,
                execution_status="unconfigured",
                execution_mode="unconfigured",
                sdk_version=sdk_version,
                api_url=self._settings.hindsight_api_url,
                bank_id=self.bank_id,
                configured=False,
                reachable=False,
                bank_verified=False,
                provider_api_version=None,
                message=(
                    "Hindsight API key is not configured. "
                    "Set HINDSIGHT_API_KEY in C:\\ExitShieldAI\\.env to enable live memory."
                ),
            )

        client = self._get_client()
        try:
            await self.ensure_bank()

            provider_version: str | None = None
            try:
                ver_resp = await self._execute(
                    "get_version",
                    lambda: client.aget_version(),
                    retryable=False,
                )
                raw_ver = getattr(ver_resp, "api_version", None)
                if isinstance(raw_ver, str) and raw_ver.strip():
                    provider_version = raw_ver.strip()
            except (NotFoundException, MemoryServiceUnavailableError, MemoryInvalidResponseError):
                provider_version = None

            return MemoryStatusResponse(
                request_id=request_id,
                execution_status="ok",
                execution_mode=self.execution_mode,
                sdk_version=sdk_version,
                api_url=self._settings.hindsight_api_url,
                bank_id=self.bank_id,
                configured=True,
                reachable=True,
                bank_verified=True,
                provider_api_version=provider_version,
                message=f"Hindsight memory bank '{self.bank_id}' is reachable and verified.",
            )
        except MemoryAuthenticationError as exc:
            return MemoryStatusResponse(
                request_id=request_id,
                execution_status="auth_failed",
                execution_mode=self.execution_mode,
                sdk_version=sdk_version,
                api_url=self._settings.hindsight_api_url,
                bank_id=self.bank_id,
                configured=True,
                reachable=True,
                bank_verified=False,
                provider_api_version=None,
                message=exc.message,
            )
        except (MemoryTimeoutError, MemoryServiceUnavailableError, MemoryRateLimitError, MemoryInvalidResponseError) as exc:
            return MemoryStatusResponse(
                request_id=request_id,
                execution_status="unavailable",
                execution_mode=self.execution_mode,
                sdk_version=sdk_version,
                api_url=self._settings.hindsight_api_url,
                bank_id=self.bank_id,
                configured=True,
                reachable=False,
                bank_verified=False,
                provider_api_version=None,
                message=exc.message,
            )

    def _format_experience_document(
        self,
        experience: OffboardingExperience,
    ) -> tuple[str, dict[str, str], list[str], bool]:
        """Sanitize and format a verified OffboardingExperience for Hindsight retain()."""
        explicit_secrets = self._settings.sensitive_values()
        redacted_any = False

        def _clean(val: str) -> str:
            nonlocal redacted_any
            cleaned, changed = sanitize_memory_text(val, explicit_secrets=explicit_secrets)
            if changed:
                redacted_any = True
            return cleaned

        role = _clean(experience.employee_role)
        department = _clean(experience.department)
        resource = _clean(experience.affected_resource)
        failure = _clean(experience.failure_description)
        root_cause = _clean(experience.root_cause) if experience.root_cause else "Not specified"
        corrective_action = _clean(experience.corrective_action)
        verified_outcome = _clean(experience.verified_outcome)
        iso_ts = experience.event_timestamp.astimezone(timezone.utc).isoformat()

        content = (
            f"[Case ID: {experience.case_id}] Verified Historical Offboarding Experience\n"
            f"Employee Role: {role}\n"
            f"Department: {department}\n"
            f"Affected Resource: {resource}\n"
            f"Historical Failure: {failure}\n"
            f"Verified Root Cause: {root_cause}\n"
            f"Corrective Action: {corrective_action}\n"
            f"Verified Outcome: {verified_outcome}\n"
            f"Verification Status: {experience.verification_status}\n"
            f"Event Timestamp: {iso_ts}"
        )

        metadata = {
            "case_id": experience.case_id,
            "employee_role": role,
            "department": department,
            "affected_resource": resource,
            "verification_status": experience.verification_status,
        }

        slug_role = re.sub(r"[^a-z0-9]+", "-", role.lower()).strip("-")
        slug_dept = re.sub(r"[^a-z0-9]+", "-", department.lower()).strip("-")
        tags = [
            f"case:{experience.case_id}",
            f"role:{slug_role}",
            f"dept:{slug_dept}",
            "verified-offboarding-lesson",
        ]

        return content, metadata, tags, redacted_any

    async def retain_experience(
        self,
        experience: OffboardingExperience,
        *,
        request_id: str,
    ) -> RetainMemoryResponse:
        """Retain a VERIFIED synthetic offboarding experience in Hindsight."""
        if experience.verification_status != "VERIFIED":
            raise UnverifiedExperienceError()

        client = self._get_client()
        if not self._bank_initialized:
            await self.ensure_bank()

        content, metadata, tags, redactions_applied = self._format_experience_document(experience)

        # Duplicate memory retention protection: ignore exact repeat payloads for same bank/case
        stable_body = "\n".join(content.splitlines()[:-1])
        fingerprint = hashlib.sha256(
            f"{self.bank_id}:{experience.case_id}:{stable_body}".encode("utf-8")
        ).hexdigest()
        if fingerprint in self._retained_fingerprints:
            logger.info(
                "Skipping duplicate Hindsight retain for case_id=%s in bank=%s",
                experience.case_id,
                self.bank_id,
            )
            return RetainMemoryResponse(
                request_id=request_id,
                execution_status="duplicate_skipped",
                execution_mode=self.execution_mode,
                bank_id=self.bank_id,
                case_id=experience.case_id,
                document_id=experience.case_id,
                items_count=0,
                redactions_applied=redactions_applied,
                deduplicated=True,
                case_references=[experience.case_id],
                retained_at=datetime.now(timezone.utc),
            )

        raw_response = await self._execute(
            "retain",
            lambda: client.aretain(
                self.bank_id,
                content,
                timestamp=experience.event_timestamp.astimezone(timezone.utc),
                context="verified_offboarding_experience",
                document_id=experience.case_id,
                metadata=metadata,
                tags=tags,
            ),
            # Retaining with explicit document_id=case_id upserts the document safely
            retryable=True,
        )

        if raw_response is None or getattr(raw_response, "success", None) is not True:
            raise MemoryInvalidResponseError(
                "Hindsight retain did not return a confirmed success response."
            )

        items_count = getattr(raw_response, "items_count", None)
        if not isinstance(items_count, int) or items_count < 1:
            raise MemoryInvalidResponseError(
                "Hindsight retain returned an invalid items_count value."
            )

        self._retained_fingerprints.add(fingerprint)

        return RetainMemoryResponse(
            request_id=request_id,
            execution_status="retained",
            execution_mode=self.execution_mode,
            bank_id=self.bank_id,
            case_id=experience.case_id,
            document_id=experience.case_id,
            items_count=items_count,
            redactions_applied=redactions_applied,
            deduplicated=False,
            case_references=[experience.case_id],
            retained_at=datetime.now(timezone.utc),
        )

    async def recall_experiences(
        self,
        request: RecallMemoryRequest,
        *,
        request_id: str,
    ) -> RecallMemoryResponse:
        """Recall relevant offboarding precedents from Hindsight."""
        client = self._get_client()
        if not self._bank_initialized:
            await self.ensure_bank()

        clean_query, _ = sanitize_memory_text(
            request.query,
            explicit_secrets=self._settings.sensitive_values(),
        )

        scope_parts: list[str] = []
        if request.role and request.role.strip():
            clean_role, _ = sanitize_memory_text(
                request.role.strip(),
                explicit_secrets=self._settings.sensitive_values(),
            )
            scope_parts.append(f"Role: {clean_role}")
        if request.department and request.department.strip():
            clean_dept, _ = sanitize_memory_text(
                request.department.strip(),
                explicit_secrets=self._settings.sensitive_values(),
            )
            scope_parts.append(f"Department: {clean_dept}")

        effective_query = (
            f"{clean_query} ({', '.join(scope_parts)})" if scope_parts else clean_query
        )

        raw_response = await self._execute(
            "recall",
            lambda: client.arecall(
                self.bank_id,
                effective_query,
                budget=request.budget,
            ),
            retryable=True,
        )

        if raw_response is None or not hasattr(raw_response, "results"):
            raise MemoryInvalidResponseError(
                "Hindsight recall response is missing the 'results' collection."
            )

        raw_results = getattr(raw_response, "results")
        if raw_results is None:
            raw_results = []
        if not isinstance(raw_results, list):
            raise MemoryInvalidResponseError(
                "Hindsight recall 'results' field is not a valid list."
            )

        items: list[RecalledMemoryItem] = []
        all_case_refs: list[str] = []

        for entry in raw_results[: request.max_results]:
            raw_text = getattr(entry, "text", None)
            if not isinstance(raw_text, str) or not raw_text.strip():
                raise MemoryInvalidResponseError(
                    "Hindsight recall item is missing non-empty text."
                )

            safe_text, _ = sanitize_memory_text(
                raw_text,
                explicit_secrets=self._settings.sensitive_values(),
            )
            doc_id = getattr(entry, "document_id", None)
            meta = getattr(entry, "metadata", None)
            tags = getattr(entry, "tags", None)
            safe_tags = [str(t) for t in tags] if isinstance(tags, list) else []

            item_cases = _extract_case_ids_from_item(
                text=safe_text,
                document_id=doc_id if isinstance(doc_id, str) else None,
                metadata=meta if isinstance(meta, dict) else None,
                tags=safe_tags,
            )
            for ref in item_cases:
                if ref not in all_case_refs:
                    all_case_refs.append(ref)

            items.append(
                RecalledMemoryItem(
                    id=getattr(entry, "id", None),
                    text=safe_text,
                    memory_type=getattr(entry, "type", None),
                    case_id=item_cases[0] if item_cases else None,
                    document_id=doc_id if isinstance(doc_id, str) else None,
                    context=getattr(entry, "context", None),
                    tags=safe_tags,
                )
            )

        return RecallMemoryResponse(
            request_id=request_id,
            execution_status="completed" if items else "empty",
            execution_mode=self.execution_mode,
            bank_id=self.bank_id,
            query=clean_query,
            total_results=len(items),
            case_references=all_case_refs,
            results=items,
        )

    async def reflect_experiences(
        self,
        request: ReflectMemoryRequest,
        *,
        request_id: str,
    ) -> ReflectMemoryResponse:
        """Synthesize grounded offboarding recommendations from Hindsight memory."""
        client = self._get_client()
        if not self._bank_initialized:
            await self.ensure_bank()

        clean_query, _ = sanitize_memory_text(
            request.query,
            explicit_secrets=self._settings.sensitive_values(),
        )

        context_lines = [
            "Ground your reflection strictly in retained historical offboarding cases.",
            "Cite relevant historical Case IDs (such as EXIT-001) when applicable.",
            "Recommend verifying potentially overlooked credentials or resources conditionally "
            "('when applicable' / 'if assigned to the employee'); never assert that a future "
            "employee possesses a specific credential without current evidence.",
        ]
        if request.role and request.role.strip():
            clean_role, _ = sanitize_memory_text(
                request.role.strip(),
                explicit_secrets=self._settings.sensitive_values(),
            )
            context_lines.append(f"Target Role Context: {clean_role}")
        if request.department and request.department.strip():
            clean_dept, _ = sanitize_memory_text(
                request.department.strip(),
                explicit_secrets=self._settings.sensitive_values(),
            )
            context_lines.append(f"Target Department Context: {clean_dept}")
        if request.context and request.context.strip():
            clean_ctx, _ = sanitize_memory_text(
                request.context.strip(),
                explicit_secrets=self._settings.sensitive_values(),
            )
            context_lines.append(f"Additional Context: {clean_ctx}")

        combined_context = "\n".join(context_lines)

        raw_response = await self._execute(
            "reflect",
            lambda: client.areflect(
                self.bank_id,
                clean_query,
                budget=request.budget,
                context=combined_context,
                include_facts=True,
            ),
            retryable=True,
        )

        if raw_response is None or not hasattr(raw_response, "text"):
            raise MemoryInvalidResponseError(
                "Hindsight reflect response is missing the 'text' field."
            )

        raw_text = getattr(raw_response, "text")
        if not isinstance(raw_text, str):
            raise MemoryInvalidResponseError(
                "Hindsight reflect 'text' field is not a string."
            )

        safe_reflection, _ = sanitize_memory_text(
            raw_text.strip(),
            explicit_secrets=self._settings.sensitive_values(),
        )

        based_on = getattr(raw_response, "based_on", None)
        memories = getattr(based_on, "memories", None) if based_on is not None else None
        fact_list = memories if isinstance(memories, list) else []

        case_refs: list[str] = []
        for fact in fact_list:
            refs = _extract_case_ids_from_item(
                text=getattr(fact, "text", None),
                document_id=getattr(fact, "document_id", None),
                metadata=getattr(fact, "metadata", None),
                tags=getattr(fact, "tags", None),
            )
            for ref in refs:
                if ref not in case_refs:
                    case_refs.append(ref)

        for ref in _extract_case_ids_from_item(text=safe_reflection):
            if ref not in case_refs:
                case_refs.append(ref)

        has_evidence = bool(safe_reflection) and (len(fact_list) > 0 or len(case_refs) > 0 or based_on is None)
        execution_status: Literal["completed", "empty"] = (
            "completed" if (safe_reflection and (has_evidence or len(fact_list) > 0)) else "empty"
        )
        # If reflection text exists even when bank had 0 supporting facts, mark empty when based_on explicitly reports 0 memories
        if based_on is not None and len(fact_list) == 0 and len(case_refs) == 0:
            execution_status = "empty"

        return ReflectMemoryResponse(
            request_id=request_id,
            execution_status=execution_status,
            execution_mode=self.execution_mode,
            bank_id=self.bank_id,
            query=clean_query,
            reflection=safe_reflection,
            supporting_facts_count=len(fact_list),
            case_references=case_refs,
        )

