"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development")
    backend_url: str = Field(default="http://localhost:8000")
    frontend_url: str = Field(default="http://localhost:8501")

    # Supabase
    supabase_url: str = Field(default="")
    supabase_anon_key: str = Field(default="")
    supabase_service_role_key: str = Field(default="")
    supabase_resume_bucket: str = Field(default="resumes")

    # Beyond Presence
    beyond_presence_api_base_url: str = Field(default="https://api.bey.dev")
    beyond_presence_embed_base_url: str = Field(default="https://bey.chat")
    beyond_presence_api_key: str = Field(default="")
    beyond_presence_avatar_id: str = Field(default="")
    beyond_presence_default_agent_id: str = Field(default="")
    beyond_presence_cleanup_agents: bool = Field(default=True)

    # Groq AI provider
    ai_provider: str = Field(default="groq")
    groq_api_base_url: str = Field(default="https://api.groq.com/openai/v1")
    groq_api_key: str = Field(default="")
    groq_model: str = Field(default="")

    # Interview and upload limits
    max_resume_size_mb: int = Field(default=10, ge=1, le=50)
    min_interview_questions: int = Field(default=15, ge=1, le=50)
    max_interview_questions: int = Field(default=25, ge=1, le=50)
    max_followup_questions: int = Field(default=5, ge=0, le=15)
    max_interview_duration_minutes: int = Field(default=45, ge=5, le=180)

    @property
    def max_resume_size_bytes(self) -> int:
        return self.max_resume_size_mb * 1024 * 1024

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_anon_key and self.supabase_service_role_key)

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key and self.groq_model)

    @property
    def beyond_presence_configured(self) -> bool:
        return bool(self.beyond_presence_api_key and self.beyond_presence_avatar_id)

    @property
    def allowed_origins(self) -> list[str]:
        origins = [self.frontend_url.rstrip("/")]
        if self.app_env.lower() == "development":
            origins.extend(["http://localhost:8501", "http://127.0.0.1:8501"])
        return sorted(set(origins))


@lru_cache
def get_settings() -> Settings:
    return Settings()
