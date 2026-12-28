"""Supabase gateway using verified Supabase Auth, PostgREST, and Storage REST APIs.

Note: Using httpx against the Supabase REST/Auth/Storage APIs keeps backend
operations async, avoids heavy sync SDK quirks across Python versions, and
strictly isolates SUPABASE_SERVICE_ROLE_KEY on the FastAPI backend.
"""

from typing import Any
from urllib.parse import quote

import httpx

from backend.core.config import Settings, get_settings
from backend.core.logging import logger


class SupabaseClientError(Exception):
    """Raised when a Supabase request fails or is misconfigured."""

    def __init__(self, message: str, status_code: int = 500, error_code: str = ""):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


class SupabaseGateway:
    """Async client wrapper for Supabase Auth, PostgREST tables, and Storage."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.supabase_url.rstrip("/")
        self.anon_key = settings.supabase_anon_key
        self.service_role_key = settings.supabase_service_role_key
        self.bucket = settings.supabase_resume_bucket

    def _ensure_configured(self) -> None:
        if not self.settings.supabase_configured:
            raise SupabaseClientError(
                "Supabase is not configured. Set SUPABASE_URL, SUPABASE_ANON_KEY, and SUPABASE_SERVICE_ROLE_KEY in .env.",
                status_code=503,
            )

    def _anon_headers(self, access_token: str | None = None) -> dict[str, str]:
        headers = {
            "apikey": self.anon_key,
            "Content-Type": "application/json",
        }
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        return headers

    def _service_headers(self, content_type: str = "application/json", extra: dict[str, str] | None = None) -> dict[str, str]:
        headers = {
            "apikey": self.service_role_key,
            "Authorization": f"Bearer {self.service_role_key}",
            "Content-Type": content_type,
        }
        if extra:
            headers.update(extra)
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str],
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        content: bytes | None = None,
        timeout: float = 20.0,
    ) -> httpx.Response:
        self._ensure_configured()
        url = f"{self.base_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=json_body,
                    content=content,
                )
        except httpx.HTTPError as exc:
            logger.error("Supabase connection error: %s", type(exc).__name__)
            raise SupabaseClientError("Could not reach Supabase service.", status_code=502) from exc

        if response.status_code >= 400:
            detail, error_code = self._extract_error_info(response)
            raise SupabaseClientError(detail, status_code=response.status_code, error_code=error_code)
        return response

    @staticmethod
    def _extract_error_info(response: httpx.Response) -> tuple[str, str]:
        try:
            data = response.json()
            if isinstance(data, dict):
                error_code = str(data.get("error_code") or data.get("code") or "")
                for key in ("msg", "message", "error_description", "error"):
                    if data.get(key):
                        return str(data[key]), error_code
                return f"Supabase request failed with status {response.status_code}.", error_code
        except ValueError:
            pass
        return f"Supabase request failed with status {response.status_code}.", ""

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------
    async def signup(self, email: str, password: str, display_name: str) -> dict[str, Any]:
        res = await self._request(
            "POST",
            "/auth/v1/signup",
            headers=self._anon_headers(),
            json_body={
                "email": email,
                "password": password,
                "data": {"display_name": display_name},
            },
        )
        return res.json()

    async def login(self, email: str, password: str) -> dict[str, Any]:
        res = await self._request(
            "POST",
            "/auth/v1/token",
            headers=self._anon_headers(),
            params={"grant_type": "password"},
            json_body={"email": email, "password": password},
        )
        return res.json()

    async def refresh_session(self, refresh_token: str) -> dict[str, Any]:
        res = await self._request(
            "POST",
            "/auth/v1/token",
            headers=self._anon_headers(),
            params={"grant_type": "refresh_token"},
            json_body={"refresh_token": refresh_token},
        )
        return res.json()

    async def logout(self, access_token: str) -> None:
        await self._request(
            "POST",
            "/auth/v1/logout",
            headers=self._anon_headers(access_token=access_token),
        )

    async def reset_password(self, email: str, redirect_to: str | None = None) -> None:
        payload: dict[str, Any] = {"email": email}
        if redirect_to:
            payload["redirect_to"] = redirect_to
        await self._request(
            "POST",
            "/auth/v1/recover",
            headers=self._anon_headers(),
            json_body=payload,
        )

    async def get_user_from_token(self, access_token: str) -> dict[str, Any]:
        res = await self._request(
            "GET",
            "/auth/v1/user",
            headers=self._anon_headers(access_token=access_token),
        )
        return res.json()

    # ------------------------------------------------------------------
    # PostgREST Table Operations (always enforce user_id ownership in services)
    # ------------------------------------------------------------------
    async def select(
        self,
        table: str,
        *,
        filters: dict[str, Any] | None = None,
        columns: str = "*",
        order: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"select": columns}
        if filters:
            for key, value in filters.items():
                params[key] = value
        if order:
            params["order"] = order
        if limit is not None:
            params["limit"] = str(limit)

        res = await self._request(
            "GET",
            f"/rest/v1/{table}",
            headers=self._service_headers(),
            params=params,
        )
        return res.json()

    async def select_one(
        self,
        table: str,
        *,
        filters: dict[str, Any],
        columns: str = "*",
    ) -> dict[str, Any] | None:
        rows = await self.select(table, filters=filters, columns=columns, limit=1)
        return rows[0] if rows else None

    async def insert(self, table: str, payload: dict[str, Any] | list[dict[str, Any]]) -> list[dict[str, Any]]:
        res = await self._request(
            "POST",
            f"/rest/v1/{table}",
            headers=self._service_headers(extra={"Prefer": "return=representation"}),
            json_body=payload,
        )
        return res.json()

    async def update(
        self,
        table: str,
        *,
        filters: dict[str, Any],
        payload: dict[str, Any],
    ) -> list[dict[str, Any]]:
        res = await self._request(
            "PATCH",
            f"/rest/v1/{table}",
            headers=self._service_headers(extra={"Prefer": "return=representation"}),
            params=filters,
            json_body=payload,
        )
        return res.json()

    async def delete(self, table: str, *, filters: dict[str, Any]) -> list[dict[str, Any]]:
        res = await self._request(
            "DELETE",
            f"/rest/v1/{table}",
            headers=self._service_headers(extra={"Prefer": "return=representation"}),
            params=filters,
        )
        return res.json()

    # ------------------------------------------------------------------
    # Private Storage Operations (resumes bucket)
    # ------------------------------------------------------------------
    async def upload_file(self, storage_path: str, file_bytes: bytes, content_type: str) -> str:
        encoded_path = quote(storage_path, safe="/")
        await self._request(
            "POST",
            f"/storage/v1/object/{self.bucket}/{encoded_path}",
            headers=self._service_headers(
                content_type=content_type,
                extra={"x-upsert": "true"},
            ),
            content=file_bytes,
            timeout=30.0,
        )
        return storage_path

    async def delete_file(self, storage_path: str) -> None:
        if not storage_path:
            return
        await self._request(
            "DELETE",
            f"/storage/v1/object/{self.bucket}",
            headers=self._service_headers(),
            json_body={"prefixes": [storage_path]},
        )


def get_supabase_gateway() -> SupabaseGateway:
    return SupabaseGateway(get_settings())
