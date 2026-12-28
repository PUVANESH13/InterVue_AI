"""Common response and auth schemas."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    app_env: str
    services: dict[str, bool]


class AuthCredentials(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=6, max_length=128)


class SignUpRequest(AuthCredentials):
    display_name: str = Field(..., min_length=1, max_length=120)


class PasswordResetRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1)


class UserProfileResponse(BaseModel):
    id: str
    email: str
    display_name: str
