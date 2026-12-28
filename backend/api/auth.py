"""Authentication endpoints proxying Supabase Auth so keys stay on the backend."""

from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.config import Settings, get_settings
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


@router.get("/api/v1/me", response_model=UserProfileResponse)
async def get_me(user: AuthenticatedUser = Depends(get_current_user)) -> UserProfileResponse:
    return UserProfileResponse(id=user.id, email=user.email, display_name=user.display_name)


@router.post("/api/v1/auth/signup", status_code=status.HTTP_201_CREATED)
async def signup(
    body: SignUpRequest,
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    try:
        result = await db.signup(body.email.strip(), body.password, body.display_name.strip())
    except SupabaseClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    user = result.get("user") or {}
    return {
        "user": {
            "id": user.get("id"),
            "email": user.get("email", body.email.strip()),
            "display_name": body.display_name.strip(),
        },
        "access_token": result.get("access_token"),
        "refresh_token": result.get("refresh_token"),
        "email_confirmation_required": result.get("access_token") is None,
    }


@router.post("/api/v1/auth/login")
async def login(
    body: AuthCredentials,
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    try:
        result = await db.login(body.email.strip(), body.password)
    except SupabaseClientError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED if exc.status_code in {400, 401} else exc.status_code,
            detail="Invalid email or password. Please try again.",
        ) from exc

    user = result.get("user") or {}
    meta = user.get("user_metadata") or {}
    return {
        "user": {
            "id": user.get("id"),
            "email": user.get("email", body.email.strip()),
            "display_name": meta.get("display_name") or body.email.split("@")[0],
        },
        "access_token": result.get("access_token"),
        "refresh_token": result.get("refresh_token"),
        "expires_in": result.get("expires_in"),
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
    return {
        "access_token": result.get("access_token"),
        "refresh_token": result.get("refresh_token"),
        "expires_in": result.get("expires_in"),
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
    try:
        await db.reset_password(body.email.strip(), redirect_to=settings.frontend_url)
    except SupabaseClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return {"message": "If an account exists for that email, a password reset link has been sent."}
