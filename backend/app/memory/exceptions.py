"""Normalized exceptions for the Hindsight persistent memory layer."""

from __future__ import annotations

from app.core.errors import AppError


class MemoryNotConfiguredError(AppError):
    """Raised when Hindsight credentials are missing or left as placeholders."""

    def __init__(
        self,
        message: str = (
            "Hindsight API credentials are not configured. "
            "Set a valid HINDSIGHT_API_KEY in C:\\ExitShieldAI\\.env."
        ),
    ) -> None:
        super().__init__(message, status_code=503, code="MEMORY_NOT_CONFIGURED")


class UnverifiedExperienceError(AppError):
    """Raised when attempting to retain an experience whose verification_status is not VERIFIED."""

    def __init__(
        self,
        message: str = (
            "Only offboarding experiences with verification_status='VERIFIED' "
            "may be retained as organizational lessons."
        ),
    ) -> None:
        super().__init__(message, status_code=422, code="UNVERIFIED_EXPERIENCE_REJECTED")


class MemoryAuthenticationError(AppError):
    """Raised when Hindsight rejects the configured API credentials."""

    def __init__(
        self,
        message: str = "Hindsight authentication failed. Verify HINDSIGHT_API_KEY and bank permissions.",
    ) -> None:
        super().__init__(message, status_code=502, code="HINDSIGHT_AUTH_FAILED")


class MemoryRateLimitError(AppError):
    """Raised when Hindsight rate limits requests (HTTP 429)."""

    def __init__(
        self,
        message: str = "Hindsight rate limit exceeded. Please wait briefly before retrying.",
    ) -> None:
        super().__init__(message, status_code=429, code="HINDSIGHT_RATE_LIMITED")


class MemoryTimeoutError(AppError):
    """Raised when a Hindsight operation exceeds HINDSIGHT_TIMEOUT_SECONDS."""

    def __init__(
        self,
        message: str = "Hindsight memory operation timed out.",
    ) -> None:
        super().__init__(message, status_code=504, code="HINDSIGHT_TIMEOUT")


class MemoryInvalidResponseError(AppError):
    """Raised when Hindsight returns an unexpected or malformed payload."""

    def __init__(
        self,
        message: str = "Received an invalid response schema from the Hindsight memory provider.",
    ) -> None:
        super().__init__(message, status_code=502, code="HINDSIGHT_INVALID_RESPONSE")


class MemoryServiceUnavailableError(AppError):
    """Raised when the Hindsight service cannot be reached or returns a 5xx error."""

    def __init__(
        self,
        message: str = "Hindsight memory service is currently unreachable or unavailable.",
    ) -> None:
        super().__init__(message, status_code=503, code="HINDSIGHT_UNAVAILABLE")

