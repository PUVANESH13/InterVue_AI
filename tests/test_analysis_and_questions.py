"""Unit tests for analysis normalization, question limits, and follow-up guards."""

import asyncio
import pytest

from backend.services.analysis_service import normalize_analysis_output
from backend.services.question_generator import decide_follow_up, validate_and_normalize_questions


def test_normalize_analysis_output_fills_safe_defaults():
    result = normalize_analysis_output({}, "Backend Engineer")
    assert result["jd_analysis"]["job_title"] == "Backend Engineer"
    assert isinstance(result["resume_analysis"]["technical_skills"], list)
    assert isinstance(result["match_summary"]["matching_skills"], list)


def test_validate_questions_deduplicates_and_caps_count():
    raw = [
        {"question_text": f"Tell me about project detail number {i}?", "category": "project_deep_dive"}
        for i in range(1, 20)
    ]
    # Add duplicate
    raw.append({"question_text": "Tell me about project detail number 1?", "category": "project_deep_dive"})
    # Add invalid category
    raw.append({"question_text": "How do you prioritize tasks under deadlines?", "category": "unknown_cat"})

    questions = validate_and_normalize_questions(raw, min_questions=15, max_questions=25)
    assert len(questions) == 20
    assert questions[-1]["category"] == "resume_based"
    assert [q["question_order"] for q in questions] == list(range(1, 21))


def test_validate_questions_rejects_too_few():
    raw = [{"question_text": f"Valid question {i}?"} for i in range(5)]
    with pytest.raises(ValueError, match="minimum required is 15"):
        validate_and_normalize_questions(raw, min_questions=15, max_questions=25)


def test_followup_respects_limit():
    decision = asyncio.run(
        decide_follow_up(
            groq=None,  # type: ignore[arg-type]
            job_title="Python Dev",
            current_question="Explain REST.",
            candidate_answer="REST uses HTTP verbs like GET and POST.",
            previous_questions=["Explain REST."],
            followups_used=5,
            max_followups=5,
            remaining_budget=3,
        )
    )
    assert decision.should_follow_up is False
    assert "limit reached" in decision.reason.lower()
