"""Resume and analysis schemas."""

from typing import Any
from pydantic import BaseModel, Field


class ResumeUploadResponse(BaseModel):
    id: str
    file_name: str
    file_type: str
    storage_path: str
    char_count: int
    preview_text: str
    extracted_data: dict[str, Any] = Field(default_factory=dict)


class AnalysisRequest(BaseModel):
    resume_id: str = Field(..., min_length=1)
    job_title: str = Field(..., min_length=2, max_length=200)
    description_text: str = Field(..., min_length=20, max_length=30000)


class AnalysisResponse(BaseModel):
    job_description_id: str
    resume_id: str
    job_title: str
    resume_analysis: dict[str, Any]
    jd_analysis: dict[str, Any]
    match_summary: dict[str, Any]
    disclaimer: str = (
        "This comparison is preparation guidance only, not a hiring probability or decision."
    )
