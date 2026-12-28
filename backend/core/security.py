"""Supabase JWT authentication dependency for protected FastAPI routes."""

from dataclasses import dataclass
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.core.config import Settings, get_settings
from backend.core.logging import logger
from backend.database.supabase import SupabaseClientError, get_supabase_gateway, SupabaseGateway

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    email: str
    display_name: str
    access_token: str


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> AuthenticatedUser:
    """Validate the Bearer access token with Supabase Auth and return the user."""
    if not settings.supabase_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase is not configured. Please set SUPABASE_URL, SUPABASE_ANON_KEY, and SUPABASE_SERVICE_ROLE_KEY.",
        )

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials.strip()
    try:
        user_data = await db.get_user_from_token(token)
    except SupabaseClientError as exc:
        logger.warning("Token validation failed: %s", exc.status_code)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired or is invalid. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user_id = user_data.get("id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token payload.",
        )

    metadata = user_data.get("user_metadata") or {}
    email = user_data.get("email") or ""
    display_name = (
        metadata.get("display_name")
        or (email.split("@")[0] if email else "Candidate")
    )
    return AuthenticatedUser(
        id=str(user_id),
        email=email,
        display_name=display_name,
        access_token=token,
    )
