"""Groq LLM provider client using the OpenAI-compatible REST API.

Model selection is strictly configurable via GROQ_MODEL (no hard-coded model name).
Available models can be checked via GET /openai/v1/models.
"""

import json
import re
from typing import Any

import httpx

from backend.core.config import Settings, get_settings
from backend.core.logging import logger

_FENCE_RE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL | re.IGNORECASE)


class GroqProviderError(Exception):
    """Raised when Groq is not configured or returns an error."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GroqClient:
    """Async client for Groq chat completions and model discovery."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.groq_api_base_url.rstrip("/")
        self.api_key = settings.groq_api_key
        self.model = settings.groq_model

    def _ensure_configured(self, require_model: bool = True) -> None:
        if not self.api_key:
            raise GroqProviderError(
                "Groq API key is not configured. Please set GROQ_API_KEY in .env.",
                status_code=503,
            )
        if require_model and not self.model:
            raise GroqProviderError(
                "Groq model is not configured. Please set GROQ_MODEL in .env after checking available models.",
                status_code=503,
            )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def list_models(self) -> list[str]:
        """Fetch currently available model IDs from the Groq API."""
        self._ensure_configured(require_model=False)
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(f"{self.base_url}/models", headers=self._headers())
        except httpx.HTTPError as exc:
            logger.error("Groq list_models connection error: %s", type(exc).__name__)
            raise GroqProviderError("Could not connect to Groq API.", status_code=502) from exc

        if response.status_code >= 400:
            raise GroqProviderError(
                f"Groq API rejected model listing (status {response.status_code}). Check GROQ_API_KEY.",
                status_code=response.status_code,
            )
        data = response.json()
        return sorted(item["id"] for item in data.get("data", []) if "id" in item)

    async def chat_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> dict[str, Any]:
        """Send a chat completion request expecting a strict JSON object response."""
        self._ensure_configured(require_model=True)

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                )
        except httpx.HTTPError as exc:
            logger.error("Groq chat completion connection error: %s", type(exc).__name__)
            raise GroqProviderError("Could not reach Groq AI service. Please try again.", status_code=502) from exc

        if response.status_code >= 400:
            # If the configured model rejects response_format json_object, retry once cleanly
            if response.status_code == 400 and "response_format" in response.text:
                payload.pop("response_format", None)
                try:
                    async with httpx.AsyncClient(timeout=60.0) as client:
                        response = await client.post(
                            f"{self.base_url}/chat/completions",
                            headers=self._headers(),
                            json=payload,
                        )
                except httpx.HTTPError as exc:
                    raise GroqProviderError("Could not reach Groq AI service.", status_code=502) from exc

        if response.status_code >= 400:
            logger.error("Groq API error status=%s", response.status_code)
            raise GroqProviderError(
                f"Groq AI request failed (status {response.status_code}). Verify GROQ_API_KEY, GROQ_MODEL, and rate limits.",
                status_code=502,
            )

        body = response.json()
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise GroqProviderError("Groq returned an unexpected response structure.") from exc

        return self.parse_json_content(content)

    @staticmethod
    def parse_json_content(content: str) -> dict[str, Any]:
        """Parse a JSON object from model output, safely stripping markdown code fences."""
        cleaned = (content or "").strip()
        match = _FENCE_RE.match(cleaned)
        if match:
            cleaned = match.group(1).strip()

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            # Try locating the outer JSON object bounds if extra commentary leaked in
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start == -1 or end == -1 or end <= start:
                raise GroqProviderError("AI provider did not return valid JSON output.")
            try:
                parsed = json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError as exc:
                raise GroqProviderError("AI provider returned malformed JSON output.") from exc

        if not isinstance(parsed, dict):
            raise GroqProviderError("AI provider response must be a JSON object.")
        return parsed


def get_groq_client() -> GroqClient:
    return GroqClient(get_settings())
