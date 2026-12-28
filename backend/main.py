"""InterVue AI FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import analysis, auth, avatar, demo, interviews, reports, resumes
from backend.core.config import get_settings
from backend.core.logging import logger
from backend.schemas.common import HealthResponse

settings = get_settings()

app = FastAPI(
    title="InterVue AI API",
    version="1.1.0",
    description=(
        "Backend API for InterVue AI — AI-powered mock interview practice platform "
        "using FastAPI, Supabase, Groq, and Beyond Presence."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(resumes.router)
app.include_router(analysis.router)
app.include_router(interviews.router)
app.include_router(avatar.router)
app.include_router(reports.router)
app.include_router(demo.router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> HealthResponse:
    """Return service health and boolean configuration readiness (no secrets exposed)."""
    current = get_settings()
    return HealthResponse(
        status="ok",
        app_env=current.app_env,
        services={
            "supabase_configured": current.supabase_configured,
            "groq_configured": current.groq_configured,
            "beyond_presence_configured": current.beyond_presence_configured
            or bool(current.beyond_presence_api_key and current.beyond_presence_default_agent_id),
        },
    )


logger.info("InterVue AI FastAPI app initialized (env=%s)", settings.app_env)
