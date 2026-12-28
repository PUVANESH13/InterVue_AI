"""Common response and auth schemas."""

import re

from pydantic import BaseModel, Field, field_validator

_SIMPLE_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_and_validate_email(value: str) -> str:
    normalized = value.strip().lower()
    if not _SIMPLE_EMAIL_RE.match(normalized):
        raise ValueError("Please enter a valid email address.")
    return normalized


class HealthResponse(BaseModel):
    status: str = "ok"
    app_env: str
    services: dict[str, bool]


class AuthCredentials(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)


class SignUpRequest(AuthCredentials):
    display_name: str = Field(..., min_length=1, max_length=120)

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Display name cannot be empty.")
        return cleaned


class PasswordResetRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1)


class UserProfileResponse(BaseModel):
    id: str
    email: str
    display_name: str
