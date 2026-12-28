"""Beyond Presence Managed Agents REST API client.

Verified endpoints from official docs (https://docs.bey.dev):
- Base URL: https://api.bey.dev
- Auth header: x-api-key: <BEYOND_PRESENCE_API_KEY>
- GET    /v1/avatars
- GET    /v1/avatars/{avatar_id}
- POST   /v1/agents
- GET    /v1/agents/{agent_id}
- DELETE /v1/agents/{agent_id}
- GET    /v1/conversations
- GET    /v1/conversations/{conversation_id}
- GET    /v1/conversations/{conversation_id}/messages
- POST   /v1/conversations/{conversation_id}/context
- Embed URL: https://bey.chat/{agent_id}

Note: Managed Agents handle the 3D avatar, voice, lip sync, microphone input,
and transcripts via the iframe embed without requiring LiveKit or ElevenLabs.
Always test with your real Beyond Presence account before claiming live support.
"""

from typing import Any

import httpx

from backend.core.config import Settings, get_settings
from backend.core.logging import logger


class BeyondPresenceError(Exception):
    """Raised when Beyond Presence is misconfigured or an API call fails."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class BeyondPresenceClient:
    """Async REST client for Beyond Presence v1 Managed Agents API."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.beyond_presence_api_base_url.rstrip("/")
        self.embed_base_url = settings.beyond_presence_embed_base_url.rstrip("/")
        self.api_key = settings.beyond_presence_api_key
        self.default_avatar_id = settings.beyond_presence_avatar_id
        self.default_agent_id = settings.beyond_presence_default_agent_id

    def _ensure_api_key(self) -> None:
        if not self.api_key:
            raise BeyondPresenceError(
                "Beyond Presence API key is not configured. Set BEYOND_PRESENCE_API_KEY in .env.",
                status_code=503,
            )

    def _ensure_avatar_configured(self) -> None:
        self._ensure_api_key()
        if not self.default_avatar_id and not self.default_agent_id:
            raise BeyondPresenceError(
                "Beyond Presence avatar is not configured. Set BEYOND_PRESENCE_AVATAR_ID in .env.",
                status_code=503,
            )

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self.api_key,
            "Content-Type": "application/json",
        }

    def build_embed_url(self, agent_id: str) -> str:
        """Build the official iframe embed URL for a Beyond Presence managed agent."""
        return f"{self.embed_base_url}/{agent_id}"

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        timeout: float = 30.0,
    ) -> Any:
        self._ensure_api_key()
        url = f"{self.base_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=self._headers(),
                    params=params,
                    json=json_body,
                )
        except httpx.HTTPError as exc:
            logger.error("Beyond Presence connection error: %s", type(exc).__name__)
            raise BeyondPresenceError(
                "Could not connect to Beyond Presence API. Check network connectivity.",
                status_code=502,
            ) from exc

        if response.status_code >= 400:
            logger.error("Beyond Presence API error status=%s path=%s", response.status_code, path)
            raise BeyondPresenceError(
                f"Beyond Presence API error (status {response.status_code}). Check your API key, avatar ID, and account limits.",
                status_code=502 if response.status_code >= 500 else response.status_code,
            )

        if response.status_code == 204 or not response.content:
            return {}
        return response.json()

    async def list_avatars(self) -> list[dict[str, Any]]:
        """List avatars available to the configured Beyond Presence account."""
        data = await self._request("GET", "/v1/avatars")
        if isinstance(data, list):
            return data
        return data.get("data", []) if isinstance(data, dict) else []

    async def get_avatar(self, avatar_id: str | None = None) -> dict[str, Any]:
        """Verify and fetch details for a specific avatar ID."""
        target = avatar_id or self.default_avatar_id
        if not target:
            raise BeyondPresenceError("No avatar_id provided or configured.", status_code=400)
        return await self._request("GET", f"/v1/avatars/{target}")

    async def create_agent(
        self,
        *,
        name: str,
        system_prompt: str,
        greeting: str,
        avatar_id: str | None = None,
        language: str = "en",
    ) -> dict[str, Any]:
        """Create a managed Beyond Presence video agent for an interview session."""
        self._ensure_avatar_configured()
        target_avatar_id = avatar_id or self.default_avatar_id
        if not target_avatar_id:
            raise BeyondPresenceError(
                "BEYOND_PRESENCE_AVATAR_ID is required to create a new avatar agent.",
                status_code=400,
            )

        payload = {
            "name": name[:100],
            "avatar_id": target_avatar_id,
            "system_prompt": system_prompt,
            "language": language,
            "greeting": greeting,
        }
        result = await self._request("POST", "/v1/agents", json_body=payload)
        agent_id = result.get("id")
        if not agent_id:
            raise BeyondPresenceError("Beyond Presence did not return an agent id.")
        result["embed_url"] = self.build_embed_url(agent_id)
        return result

    async def get_agent(self, agent_id: str) -> dict[str, Any]:
        """Fetch details of an existing managed agent."""
        result = await self._request("GET", f"/v1/agents/{agent_id}")
        if isinstance(result, dict) and result.get("id"):
            result["embed_url"] = self.build_embed_url(result["id"])
        return result

    async def delete_agent(self, agent_id: str) -> None:
        """Delete a disposable per-interview managed agent."""
        await self._request("DELETE", f"/v1/agents/{agent_id}")

    async def list_conversations(self, *, agent_id: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        """List conversations, optionally filtered by agent_id."""
        params: dict[str, Any] = {"limit": limit}
        if agent_id:
            params["agent_id"] = agent_id
        data = await self._request("GET", "/v1/conversations", params=params)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("data") or data.get("items") or []
        return []

    async def get_conversation(self, conversation_id: str) -> dict[str, Any]:
        """Retrieve conversation metadata."""
        return await self._request("GET", f"/v1/conversations/{conversation_id}")

    async def get_conversation_messages(self, conversation_id: str) -> list[dict[str, Any]]:
        """Retrieve ordered transcript messages for a conversation."""
        data = await self._request("GET", f"/v1/conversations/{conversation_id}/messages")
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("data") or data.get("messages") or []
        return []

    async def send_conversation_context(self, conversation_id: str, context: str) -> dict[str, Any]:
        """Send dynamic context/state instructions to an active conversation."""
        return await self._request(
            "POST",
            f"/v1/conversations/{conversation_id}/context",
            json_body={"context": context},
        )


def get_beyond_presence_client() -> BeyondPresenceClient:
    return BeyondPresenceClient(get_settings())
