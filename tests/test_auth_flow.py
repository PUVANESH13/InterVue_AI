"""Tests for automatic login after signup, login, logout, and error sanitization."""

from fastapi.testclient import TestClient

from backend.core.config import Settings, get_settings
from backend.database.supabase import SupabaseClientError, get_supabase_gateway
from backend.main import app


class FakeSupabaseGateway:
    def __init__(self, *, signup_result=None, signup_error=None, login_result=None, login_error=None, user_result=None, user_error=None):
        self.signup_result = signup_result
        self.signup_error = signup_error
        self.login_result = login_result
        self.login_error = login_error
        self.user_result = user_result
        self.user_error = user_error
        self.last_signup_args = None
        self.last_login_args = None
        self.logged_out_tokens: list[str] = []

    async def signup(self, email: str, password: str, display_name: str):
        self.last_signup_args = (email, password, display_name)
        if self.signup_error:
            raise self.signup_error
        return self.signup_result

    async def login(self, email: str, password: str):
        self.last_login_args = (email, password)
        if self.login_error:
            raise self.login_error
        return self.login_result

    async def get_user_from_token(self, access_token: str):
        if self.user_error:
            raise self.user_error
        return self.user_result

    async def logout(self, access_token: str):
        self.logged_out_tokens.append(access_token)


def _configured_settings() -> Settings:
    return Settings(
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        supabase_service_role_key="service-role-key",
    )


def _make_client(fake_db: FakeSupabaseGateway) -> TestClient:
    app.dependency_overrides[get_supabase_gateway] = lambda: fake_db
    app.dependency_overrides[get_settings] = _configured_settings
    return TestClient(app)


def _clear_overrides() -> None:
    app.dependency_overrides.clear()


def test_signup_returns_session_for_auto_login():
    fake = FakeSupabaseGateway(
        signup_result={
            "user": {
                "id": "user-123",
                "email": "alice@example.com",
                "user_metadata": {"display_name": "Alice"},
            },
            "access_token": "acc-token-123",
            "refresh_token": "ref-token-123",
            "expires_in": 3600,
        }
    )
    client = _make_client(fake)
    try:
        resp = client.post(
            "/api/v1/auth/signup",
            json={
                "display_name": "  Alice  ",
                "email": "  Alice@Example.COM  ",
                "password": "StrongPassword123!",
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["access_token"] == "acc-token-123"
        assert body["refresh_token"] == "ref-token-123"
        assert body["user"] == {
            "id": "user-123",
            "email": "alice@example.com",
            "display_name": "Alice",
        }
        assert "email_confirmation_required" not in body
        assert fake.last_signup_args[0] == "alice@example.com"
        assert fake.last_signup_args[2] == "Alice"
    finally:
        _clear_overrides()


def test_signup_reads_nested_session_object():
    fake = FakeSupabaseGateway(
        signup_result={
            "user": {"id": "user-456", "email": "bob@example.com"},
            "session": {
                "access_token": "nested-acc",
                "refresh_token": "nested-ref",
                "expires_in": 3600,
            },
        }
    )
    client = _make_client(fake)
    try:
        resp = client.post(
            "/api/v1/auth/signup",
            json={"display_name": "Bob", "email": "bob@example.com", "password": "password123"},
        )
        assert resp.status_code == 201
        assert resp.json()["access_token"] == "nested-acc"
        assert resp.json()["refresh_token"] == "nested-ref"
    finally:
        _clear_overrides()


def test_signup_without_access_token_does_not_succeed():
    fake = FakeSupabaseGateway(
        signup_result={
            "user": {"id": "user-789", "email": "new@example.com", "identities": [{"id": "id-1"}]},
            "access_token": None,
            "refresh_token": None,
        }
    )
    client = _make_client(fake)
    try:
        resp = client.post(
            "/api/v1/auth/signup",
            json={"display_name": "New", "email": "new@example.com", "password": "password123"},
        )
        assert resp.status_code == 400
        assert "active session" in resp.json()["detail"].lower()
    finally:
        _clear_overrides()


def test_signup_duplicate_email_empty_identities_returns_409():
    fake = FakeSupabaseGateway(
        signup_result={
            "user": {"id": "existing-id", "email": "dup@example.com", "identities": []},
            "access_token": None,
        }
    )
    client = _make_client(fake)
    try:
        resp = client.post(
            "/api/v1/auth/signup",
            json={"display_name": "Dup", "email": "dup@example.com", "password": "password123"},
        )
        assert resp.status_code == 409
        assert "already exists" in resp.json()["detail"].lower()
    finally:
        _clear_overrides()


def test_signup_duplicate_email_error_returns_409():
    fake = FakeSupabaseGateway(
        signup_error=SupabaseClientError(
            "User already registered",
            status_code=422,
            error_code="user_already_exists",
        )
    )
    client = _make_client(fake)
    try:
        resp = client.post(
            "/api/v1/auth/signup",
            json={"display_name": "Alice", "email": "alice@example.com", "password": "password123"},
        )
        assert resp.status_code == 409
        assert "already exists" in resp.json()["detail"].lower()
    finally:
        _clear_overrides()


def test_signup_invalid_email_and_weak_password():
    fake = FakeSupabaseGateway(
        signup_error=SupabaseClientError(
            "Password should be at least 6 characters",
            status_code=422,
            error_code="weak_password",
        )
    )
    client = _make_client(fake)
    try:
        bad_email = client.post(
            "/api/v1/auth/signup",
            json={"display_name": "Alice", "email": "not-an-email", "password": "password123"},
        )
        assert bad_email.status_code == 422

        weak_pw = client.post(
            "/api/v1/auth/signup",
            json={"display_name": "Alice", "email": "alice@example.com", "password": "password123"},
        )
        assert weak_pw.status_code == 400
        assert "weak" in weak_pw.json()["detail"].lower()
    finally:
        _clear_overrides()


def test_login_normalizes_email_and_rejects_bad_password():
    fake = FakeSupabaseGateway(
        login_result={
            "user": {
                "id": "user-123",
                "email": "alice@example.com",
                "user_metadata": {"display_name": "Alice"},
            },
            "access_token": "login-acc",
            "refresh_token": "login-ref",
            "expires_in": 3600,
        }
    )
    client = _make_client(fake)
    try:
        ok_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "  ALICE@Example.com ", "password": "password123"},
        )
        assert ok_resp.status_code == 200
        assert ok_resp.json()["access_token"] == "login-acc"
        assert fake.last_login_args[0] == "alice@example.com"

        fake.login_error = SupabaseClientError("Invalid login credentials", status_code=400)
        bad_resp = client.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.com", "password": "wrongpassword"},
        )
        assert bad_resp.status_code == 401
        assert bad_resp.json()["detail"] == "Invalid email or password. Please try again."
    finally:
        _clear_overrides()


def test_logout_and_expired_token():
    fake = FakeSupabaseGateway(
        user_result={
            "id": "user-123",
            "email": "alice@example.com",
            "user_metadata": {"display_name": "Alice"},
        }
    )
    client = _make_client(fake)
    try:
        out_resp = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": "Bearer valid-token"},
        )
        assert out_resp.status_code == 200
        assert fake.logged_out_tokens == ["valid-token"]

        fake.user_error = SupabaseClientError("JWT expired", status_code=401)
        me_resp = client.get(
            "/api/v1/me",
            headers={"Authorization": "Bearer expired-token"},
        )
        assert me_resp.status_code == 401
        assert "expired" in me_resp.json()["detail"].lower()
    finally:
        _clear_overrides()
