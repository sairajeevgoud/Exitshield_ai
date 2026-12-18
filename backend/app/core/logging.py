"""Logging configuration with credential redaction safeguards."""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable

REDACTED = "[REDACTED]"

_CREDENTIAL_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-~+/]+=*"), rf"\1{REDACTED}"),
    (re.compile(r"\bgsk_[A-Za-z0-9]{8,}\b"), REDACTED),
    (
        re.compile(
            r"(?i)\b(api[_-]?key|secret|token|password|authorization)\b(\s*[:=]\s*)([^\s,;\"']+)"
        ),
        rf"\1\2{REDACTED}",
    ),
)


def redact_sensitive_text(message: str, explicit_secrets: Iterable[str] = ()) -> str:
    """Scrub known secret values and common credential patterns from text."""
    sanitized = message
    for secret in explicit_secrets:
        if secret and secret in sanitized:
            sanitized = sanitized.replace(secret, REDACTED)
    for pattern, replacement in _CREDENTIAL_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class CredentialRedactionFilter(logging.Filter):
    """Logging filter that strips API keys and auth tokens before emission."""

    def __init__(self, explicit_secrets: Iterable[str] = ()) -> None:
        super().__init__()
        self._explicit_secrets = tuple(s for s in explicit_secrets if s)

    def filter(self, record: logging.LogRecord) -> bool:
        rendered = record.getMessage()
        record.msg = redact_sensitive_text(rendered, self._explicit_secrets)
        record.args = ()
        return True


def configure_logging(level: str = "INFO", explicit_secrets: Iterable[str] = ()) -> logging.Logger:
    """Configure application logger with credential redaction enabled."""
    logger = logging.getLogger("exitshield")
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)

    redaction_filter = CredentialRedactionFilter(explicit_secrets=explicit_secrets)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        handler.addFilter(redaction_filter)
        logger.addHandler(handler)
    else:
        for handler in logger.handlers:
            handler.filters = [
                f for f in handler.filters if not isinstance(f, CredentialRedactionFilter)
            ]
            handler.addFilter(redaction_filter)

    logger.propagate = False
    return logger

