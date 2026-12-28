"""Unit tests for evaluation rubric weights, grades, and insufficient-evidence guard."""

import asyncio

from backend.services.evaluation_service import (
    CATEGORY_WEIGHTS,
    compute_weighted_score,
    evaluate_interview,
    score_to_grade,
)


def test_category_weights_sum_to_one():
    assert round(sum(CATEGORY_WEIGHTS.values()), 5) == 1.0


def test_grade_bands():
    assert score_to_grade(95) == "A+"
    assert score_to_grade(85) == "A"
    assert score_to_grade(72) == "B"
    assert score_to_grade(63) == "C"
    assert score_to_grade(45) == "D"
    assert score_to_grade(None) == "N/A"


def test_compute_weighted_score_returns_expected_grade():
    scores = {
        "technical_correctness": {"score": 90},
        "relevance_completeness": {"score": 80},
        "project_understanding": {"score": 85},
        "problem_solving": {"score": 75},
        "jd_knowledge": {"score": 80},
        "communication_clarity": {"score": 90},
        "hr_behavioural": {"score": 80},
    }
    overall, grade = compute_weighted_score(scores)
    assert overall == 83.8
    assert grade == "A"


def test_compute_weighted_score_returns_unavailable_when_evidence_insufficient():
    scores = {
        "technical_correctness": {"score": None},
        "hr_behavioural": {"score": 80},  # only 5% weight
    }
    overall, grade = compute_weighted_score(scores)
    assert overall is None
    assert grade == "N/A"


def test_evaluate_interview_with_zero_transcripts_does_not_fabricate_score():
    result = asyncio.run(
        evaluate_interview(
            groq=None,  # type: ignore[arg-type]
            job_title="Junior Python Developer",
            candidate_name="Test User",
            resume_analysis={},
            jd_analysis={},
            questions=[{"id": "q1", "question_order": 1, "question_text": "Tell me about yourself."}],
            answers_by_question_id={},
        )
    )
    assert result["overall_score"] is None
    assert result["grade"] == "N/A"
    assert result["score_available"] is False
    assert result["limitations"]
