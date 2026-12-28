"""Interview question and follow-up schemas."""

from typing import Any
from pydantic import BaseModel, Field


ALLOWED_QUESTION_CATEGORIES = {
    "self_introduction",
    "resume_based",
    "project_deep_dive",
    "jd_technical",
    "problem_solving",
    "hr_behavioural",
    "communication",
    "salary_expectation",
    "follow_up",
}


class QuestionItem(BaseModel):
    id: str | None = None
    question_order: int = Field(..., ge=1)
    question_text: str = Field(..., min_length=5, max_length=1000)
    category: str = Field(default="resume_based")
    difficulty: str = Field(default="medium")
    metadata: dict[str, Any] = Field(default_factory=dict)


class FollowUpDecision(BaseModel):
    should_follow_up: bool
    reason: str
    followup_question: str | None = None
    category: str = "follow_up"
    difficulty: str = "medium"
