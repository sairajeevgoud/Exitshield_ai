"""Optional Groq LLM reasoning client (used only when GROQ_API_KEY is configured)."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import Settings
from app.core.logging import redact_sensitive_text

logger = logging.getLogger("exitshield.groq")

GROQ_CHAT_COMPLETIONS_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqReasoningClient:
    """Lightweight async Groq client using httpx; never fabricates LLM calls."""

    def __init__(self, settings: Settings, *, timeout_seconds: float = 20.0) -> None:
        self._settings = settings
        self._timeout = timeout_seconds

    @property
    def configured(self) -> bool:
        return self._settings.groq_configured

    async def synthesize_assurance_guidance(
        self,
        *,
        employee_summary: str,
        recalled_precedents: list[str],
        reflection_summary: str,
    ) -> str | None:
        """Call Groq Chat Completions when configured; return None if unconfigured or unavailable."""
        if not self.configured:
            return None

        api_key = self._settings.groq_api_key.get_secret_value().strip()
        system_prompt = (
            "You are ExitShield AI, an offboarding security and continuity assurance advisor. "
            "Summarize key offboarding precautions in 2-4 concise sentences grounded strictly in "
            "the employee's assigned systems and recalled historical precedents. Never assert "
            "that an employee holds a specific credential without evidence; recommend verifying "
            "historical patterns conditionally when applicable."
        )
        precedent_block = "\n".join(f"- {item}" for item in recalled_precedents) or "- None recalled"
        user_prompt = (
            f"Employee & Assets:\n{employee_summary}\n\n"
            f"Recalled Historical Incidents:\n{precedent_block}\n\n"
            f"Hindsight Reflection:\n{reflection_summary or 'None'}"
        )

        payload: dict[str, Any] = {
            "model": self._settings.groq_model,
            "temperature": 0.1,
            "max_tokens": 350,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    GROQ_CHAT_COMPLETIONS_URL,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
            if response.status_code != 200:
                logger.warning("Groq API returned HTTP %s; falling back to Hindsight synthesis.", response.status_code)
                return None

            data = response.json()
            choices = data.get("choices") or []
            if not choices:
                return None
            content = choices[0].get("message", {}).get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()
            return None
        except Exception as exc:
            sanitized = redact_sensitive_text(
                f"{type(exc).__name__}: {exc}",
                self._settings.sensitive_values(),
            )
            logger.warning("Groq call failed (%s); falling back to Hindsight synthesis.", sanitized)
            return None

