from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod

import httpx

from app.core.config import Settings
from app.core.exceptions import LLMConfigurationError, LLMProviderError
from app.schemas.text import TextTask


def _task_prompt(task: TextTask, text: str) -> str:
    instructions = {
        TextTask.SUMMARIZE: (
            "Summarize the following text in 2-4 short sentences. "
            "Preserve key facts and names. Do not add a preamble."
        ),
        TextTask.REWRITE_PROFESSIONAL: (
            "Rewrite the following text in clear, professional tone suitable for email or documentation. "
            "Keep the meaning; do not invent facts."
        ),
        TextTask.EXTRACT_BULLETS: (
            "Extract the main actionable points or ideas as a markdown bullet list (lines starting with '- '). "
            "If there are few points, still use bullets. No preamble."
        ),
    }
    return f"{instructions[task]}\n\n---\n\n{text}"


class LLMProvider(ABC):
    name: str

    @abstractmethod
    async def complete(self, task: TextTask, text: str) -> str:
        raise NotImplementedError


class MockLLMProvider(LLMProvider):
    """Deterministic stand-in for demos and tests without network or API keys."""

    name = "mock"

    async def complete(self, task: TextTask, text: str) -> str:
        preview = text[:200] + ("…" if len(text) > 200 else "")
        if task is TextTask.SUMMARIZE:
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
            core = " ".join(sentences[:2]) if sentences else preview
            return f"[mock summarize] {core}"
        if task is TextTask.REWRITE_PROFESSIONAL:
            return f"[mock professional rewrite] {preview}"
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()][:8]
        bullets = "\n".join(f"- {ln[:120]}" for ln in lines) or "- (no distinct lines found)"
        return f"[mock bullets]\n{bullets}"


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise LLMConfigurationError("OPENAI_API_KEY is not set")
        self._settings = settings

    async def complete(self, task: TextTask, text: str) -> str:
        user_content = _task_prompt(task, text)
        payload = {
            "model": self._settings.openai_model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a precise writing assistant. Follow instructions exactly.",
                },
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.3,
        }
        headers = {
            "Authorization": f"Bearer {self._settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._settings.openai_base_url.rstrip('/')}/chat/completions"
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.RequestError as exc:
            raise LLMProviderError(f"OpenAI request failed: {exc}") from exc

        if response.status_code >= 400:
            raise LLMProviderError(
                f"OpenAI returned {response.status_code}: {response.text[:500]}"
            )

        try:
            data = response.json()
            choice = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, json.JSONDecodeError) as exc:
            raise LLMProviderError("Unexpected OpenAI response shape") from exc

        if not isinstance(choice, str) or not choice.strip():
            raise LLMProviderError("OpenAI returned empty content")
        return choice.strip()


def build_llm_provider(settings: Settings) -> LLMProvider:
    if settings.openai_api_key:
        return OpenAIProvider(settings)
    return MockLLMProvider()
