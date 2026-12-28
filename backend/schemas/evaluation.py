"""Evaluation and report schemas."""

from typing import Any
from pydantic import BaseModel, Field


class ReportResponse(BaseModel):
    id: str | None = None
    interview_id: str
    candidate_name: str
    job_title: str
    interview_date: str | None = None
    status: str
    overall_score: float | None = None
    grade: str
    score_available: bool
    category_scores: dict[str, Any] = Field(default_factory=dict)
    resume_jd_summary: dict[str, Any] = Field(default_factory=dict)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    question_feedback: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "This report is for interview practice only and is not a hiring or rejection decision. "
        "Sample improved answers are AI-generated examples."
    )
    is_demo: bool = False
