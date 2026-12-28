"""Interview session lifecycle and answer schemas."""

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class InterviewStatus(str, Enum):
    CREATED = "created"
    PREPARING = "preparing"
    READY = "ready"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class CreateInterviewRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    job_description_id: str = Field(..., min_length=1)
    candidate_name: str = Field(..., min_length=1, max_length=120)
    job_title: str = Field(..., min_length=2, max_length=200)
    question_count: int = Field(default=18, ge=15, le=25)


class SubmitAnswerRequest(BaseModel):
    question_id: str = Field(..., min_length=1)
    transcript_text: str = Field(..., min_length=1, max_length=15000)
    request_followup: bool = True


class SyncTranscriptRequest(BaseModel):
    conversation_id: str | None = None
    conversation_messages: list[dict[str, Any]] | None = None


class InterviewSummaryResponse(BaseModel):
    id: str
    candidate_name: str
    job_title: str
    status: str
    question_limit: int
    answered_count: int = 0
    created_at: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    has_report: bool = False


class PrepareAvatarRequest(BaseModel):
    avatar_id: str | None = None
    use_default_agent: bool = False


class PocAgentRequest(BaseModel):
    avatar_id: str | None = None
    greeting: str = Field(
        default="Hello! I am your InterVue AI interviewer proof of concept. Can you hear me clearly and see my lips moving in sync?",
        max_length=500,
    )
    system_prompt: str = Field(
        default="You are a friendly mock interviewer running a quick audio, video, and lip-sync proof of concept. Respond briefly in one or two sentences.",
        max_length=1500,
    )
