"""Unit tests for Groq JSON parsing and Beyond Presence client helpers."""

import pytest

from backend.core.config import Settings
from backend.providers.beyond_presence.client import BeyondPresenceClient, BeyondPresenceError
from backend.providers.groq_client import GroqClient, GroqProviderError


def test_groq_parse_json_with_code_fences():
    raw = '```json\n{"ok": true, "questions": [1, 2]}\n```'
    parsed = GroqClient.parse_json_content(raw)
    assert parsed == {"ok": True, "questions": [1, 2]}


def test_groq_parse_json_rejects_non_json():
    with pytest.raises(GroqProviderError):
        GroqClient.parse_json_content("no json here at all")


def test_beyond_presence_embed_url_builder():
    settings = Settings(beyond_presence_embed_base_url="https://bey.chat/")
    client = BeyondPresenceClient(settings)
    assert client.build_embed_url("agent-123") == "https://bey.chat/agent-123"


def test_beyond_presence_missing_key_raises_error():
    import asyncio

    settings = Settings(beyond_presence_api_key="", beyond_presence_avatar_id="")
    client = BeyondPresenceClient(settings)
    with pytest.raises(BeyondPresenceError) as exc:
        asyncio.run(client.list_avatars())
    assert exc.value.status_code == 503
