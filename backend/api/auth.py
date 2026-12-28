"""Authentication endpoints proxying Supabase Auth so keys stay on the backend."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.config import Settings, get_settings
from backend.core.logging import logger
from backend.core.security import AuthenticatedUser, get_current_user
from backend.database.supabase import SupabaseClientError, SupabaseGateway, get_supabase_gateway
from backend.schemas.common import (
    AuthCredentials,
    PasswordResetRequest,
    RefreshTokenRequest,
    SignUpRequest,
    UserProfileResponse,
)

router = APIRouter(tags=["auth"])


def _extract_session_fields(result: dict[str, Any]) -> tuple[str | None, str | None, Any]:
    """Read tokens whether returned top-level or nested under 'session'."""
    nested = result.get("session") if isinstance(result.get("session"), dict) else {}
    access_token = result.get("access_token") or nested.get("access_token")
    refresh_token = result.get("refresh_token") or nested.get("refresh_token")
    expires_in = result.get("expires_in") or nested.get("expires_in")
    access_token = access_token.strip() if isinstance(access_token, str) and access_token.strip() else None
    refresh_token = refresh_token.strip() if isinstance(refresh_token, str) and refresh_token.strip() else None
    return access_token, refresh_token, expires_in


def _map_signup_error(exc: SupabaseClientError) -> HTTPException:
    """Return a user-friendly HTTP error without exposing raw Supabase internals."""
    code = exc.error_code.lower()
    msg = exc.message.lower()

    if exc.status_code == 503:
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable. Please try again later.",
        )
    if exc.status_code == 429 or "rate_limit" in code or "rate limit" in msg:
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many signup attempts. Please wait a moment and try again.",
        )
    if (
        code in {"user_already_exists", "email_exists"}
        or "already registered" in msg
        or "already exists" in msg
        or "duplicate" in msg
    ):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in instead.",
        )
    if "weak_password" in code or "weak password" in msg or "password should be" in msg or "password is known" in msg:
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password is too weak. Please choose a stronger password with at least 6 characters.",
        )
    if "email_address_invalid" in code or "invalid email" in msg or "unable to validate email" in msg:
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid email address.",
        )
    if exc.status_code in {500, 502, 504}:
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to reach the authentication service right now. Please try again.",
        )
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Could not create your account. Please verify your details and try again.",
    )


@router.get("/api/v1/me", response_model=UserProfileResponse)
async def get_me(user: AuthenticatedUser = Depends(get_current_user)) -> UserProfileResponse:
    return UserProfileResponse(id=user.id, email=user.email, display_name=user.display_name)


@router.post("/api/v1/auth/signup", status_code=status.HTTP_201_CREATED)
async def signup(
    body: SignUpRequest,
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    email = body.email.strip().lower()
    display_name = body.display_name.strip()
    try:
        result = await db.signup(email, body.password, display_name)
    except SupabaseClientError as exc:
        logger.warning("Signup failed with status=%s code=%s", exc.status_code, exc.error_code or "none")
        raise _map_signup_error(exc) from exc

    user = result.get("user") if isinstance(result.get("user"), dict) else {}
    user_id = user.get("id") or result.get("id")
    access_token, refresh_token, expires_in = _extract_session_fields(result)

    if not user_id:
        logger.warning("Signup response missing user id")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Account creation response was incomplete. Please try again.",
        )

    if not access_token:
        # When Supabase Confirm Email is enabled, duplicate signups may return an empty identities list.
        identities = user.get("identities")
        if isinstance(identities, list) and len(identities) == 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Please log in instead.",
            )
        logger.warning("Signup succeeded without returning an access token")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Your account was created, but an active session was not returned for automatic login. "
                "Please ensure email confirmation is disabled in Supabase Auth settings, or try logging in."
            ),
        )

    user_meta = user.get("user_metadata") if isinstance(user.get("user_metadata"), dict) else {}
    return {
        "user": {
            "id": str(user_id),
            "email": str(user.get("email") or email).strip().lower(),
            "display_name": str(user_meta.get("display_name") or display_name),
        },
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": expires_in,
    }


@router.post("/api/v1/auth/login")
async def login(
    body: AuthCredentials,
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    email = body.email.strip().lower()
    try:
        result = await db.login(email, body.password)
    except SupabaseClientError as exc:
        logger.warning("Login failed with status=%s code=%s", exc.status_code, exc.error_code or "none")
        if exc.status_code == 503:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service is temporarily unavailable. Please try again later.",
            ) from exc
        if exc.status_code == 429:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Please wait a moment and try again.",
            ) from exc
        if exc.status_code in {500, 502, 504}:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to reach the authentication service right now. Please try again.",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. Please try again.",
        ) from exc

    user = result.get("user") if isinstance(result.get("user"), dict) else {}
    user_id = user.get("id")
    access_token, refresh_token, expires_in = _extract_session_fields(result)
    if not user_id or not access_token:
        logger.warning("Login response missing user id or access token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. Please try again.",
        )

    meta = user.get("user_metadata") if isinstance(user.get("user_metadata"), dict) else {}
    return {
        "user": {
            "id": str(user_id),
            "email": str(user.get("email") or email).strip().lower(),
            "display_name": str(meta.get("display_name") or email.split("@")[0]),
        },
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": expires_in,
    }


@router.post("/api/v1/auth/refresh")
async def refresh_token(
    body: RefreshTokenRequest,
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    try:
        result = await db.refresh_session(body.refresh_token)
    except SupabaseClientError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session refresh failed. Please sign in again.",
        ) from exc
    access_token, new_refresh_token, expires_in = _extract_session_fields(result)
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session refresh failed. Please sign in again.",
        )
    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "expires_in": expires_in,
    }


@router.post("/api/v1/auth/logout")
async def logout(
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    try:
        await db.logout(user.access_token)
    except SupabaseClientError:
        pass
    return {"message": "Signed out successfully."}


@router.post("/api/v1/auth/reset-password")
async def reset_password(
    body: PasswordResetRequest,
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    email = body.email.strip().lower()
    try:
        await db.reset_password(email, redirect_to=settings.frontend_url)
    except SupabaseClientError as exc:
        logger.warning("Password reset request failed with status=%s", exc.status_code)
        if exc.status_code == 429:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many reset requests. Please wait a moment and try again.",
            ) from exc
        if exc.status_code in {500, 502, 503, 504}:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to send reset link right now. Please try again later.",
            ) from exc
    return {"message": "If an account exists for that email, a password reset link has been sent."}
