"""Sensitive data scrubbing for persistent memory inputs and outputs."""

from __future__ import annotations

import re
from collections.abc import Iterable

from app.core.logging import REDACTED, redact_sensitive_text

_PEM_BLOCK_PATTERN = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.IGNORECASE,
)

_TOKEN_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{12,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{16,}\b"),
    re.compile(r"\bgsk_[A-Za-z0-9]{8,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)

_EMAIL_PATTERN = re.compile(r"\b([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")

_SAFE_SYNTHETIC_DOMAINS = ("example.com", "example.org", "example.net")


def _redact_non_synthetic_emails(text: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        domain = match.group(2).lower()
        if domain.endswith(".example") or domain in _SAFE_SYNTHETIC_DOMAINS:
            return match.group(0)
        return "[REDACTED_EMAIL]"

    return _EMAIL_PATTERN.sub(_replace, text)


def sanitize_memory_text(
    text: str,
    explicit_secrets: Iterable[str] = (),
) -> tuple[str, bool]:
    """Scrub secrets, tokens, private keys, and non-synthetic emails from memory text.

    Returns:
        Tuple of (sanitized_text, redactions_applied).
    """
    working = _PEM_BLOCK_PATTERN.sub("[REDACTED_PRIVATE_KEY]", text)
    for pattern in _TOKEN_PATTERNS:
        working = pattern.sub(REDACTED, working)
    working = redact_sensitive_text(working, explicit_secrets=explicit_secrets)
    working = _redact_non_synthetic_emails(working)
    return working, (working != text)

