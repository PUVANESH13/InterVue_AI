"""Beyond Presence avatar status, verification, and Groq model discovery routes."""

from fastapi import APIRouter, Depends, HTTPException

from backend.core.config import Settings, get_settings
from backend.core.security import AuthenticatedUser, get_current_user
from backend.providers.beyond_presence.client import (
    BeyondPresenceClient,
    BeyondPresenceError,
    get_beyond_presence_client,
)
from backend.providers.groq_client import GroqClient, GroqProviderError, get_groq_client
from backend.schemas.interview import PocAgentRequest

router = APIRouter(prefix="/api/v1/avatar", tags=["avatar"])


@router.get("/status")
async def avatar_status(
    settings: Settings = Depends(get_settings),
) -> dict:
    """Return non-secret configuration readiness status for Beyond Presence and Groq."""
    return {
        "provider": "beyond_presence",
        "embed_mode": "managed_agent_iframe",
        "api_key_configured": bool(settings.beyond_presence_api_key),
        "avatar_id_configured": bool(settings.beyond_presence_avatar_id),
        "default_agent_configured": bool(settings.beyond_presence_default_agent_id),
        "ready": settings.beyond_presence_configured or bool(
            settings.beyond_presence_api_key and settings.beyond_presence_default_agent_id
        ),
        "groq_api_key_configured": bool(settings.groq_api_key),
        "groq_model_configured": bool(settings.groq_model),
        "groq_model": settings.groq_model or None,
        "note": (
            "Beyond Presence Managed Agents handle 3D avatar, voice, lip sync, microphone input, "
            "and transcripts via the embedded bey.chat iframe. Verify with your live account before production use."
        ),
    }


@router.get("/avatars")
async def list_avatars(
    _user: AuthenticatedUser = Depends(get_current_user),
    bey: BeyondPresenceClient = Depends(get_beyond_presence_client),
) -> dict:
    try:
        avatars = await bey.list_avatars()
        return {"avatars": avatars}
    except BeyondPresenceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/poc-agent")
async def create_poc_agent(
    body: PocAgentRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
    bey: BeyondPresenceClient = Depends(get_beyond_presence_client),
) -> dict:
    """Phase 5 helper: create a temporary Beyond Presence agent to verify voice & lip sync in browser."""
    try:
        agent = await bey.create_agent(
            name="InterVue AI POC",
            system_prompt=body.system_prompt,
            greeting=body.greeting,
            avatar_id=body.avatar_id,
            language="en",
        )
        return {
            "agent_id": agent["id"],
            "embed_url": agent["embed_url"],
            "note": "Test voice output, lip sync, and microphone input in the iframe below.",
        }
    except BeyondPresenceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/groq-models")
async def list_groq_models(
    _user: AuthenticatedUser = Depends(get_current_user),
    groq: GroqClient = Depends(get_groq_client),
) -> dict:
    """List live models available to the configured GROQ_API_KEY."""
    try:
        models = await groq.list_models()
        return {"models": models, "configured_model": groq.model or None}
    except GroqProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
