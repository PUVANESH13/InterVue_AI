"""Report persistence, completion orchestration, and retrieval service."""

from datetime import datetime, timezone
from typing import Any

from backend.core.config import Settings
from backend.database.supabase import SupabaseGateway
from backend.providers.beyond_presence.client import BeyondPresenceClient
from backend.providers.groq_client import GroqClient, GroqProviderError
from backend.schemas.interview import InterviewStatus
from backend.services.evaluation_service import evaluate_interview
from backend.services.interview_service import (
    InterviewServiceError,
    cleanup_avatar_agent_safely,
    get_owned_interview,
)


async def complete_and_generate_report(
    *,
    db: SupabaseGateway,
    groq: GroqClient,
    bey: BeyondPresenceClient,
    settings: Settings,
    user_id: str,
    interview_id: str,
) -> dict[str, Any]:
    """Evaluate interview answers, save report in Supabase, and mark COMPLETED only after success."""
    session = await get_owned_interview(db, user_id, interview_id)
    if session["status"] not in {
        InterviewStatus.IN_PROGRESS.value,
        InterviewStatus.READY.value,
        InterviewStatus.CANCELLED.value,
    }:
        existing = await db.select_one(
            "interview_reports", filters={"interview_id": f"eq.{interview_id}"}
        )
        if existing and session["status"] == InterviewStatus.COMPLETED.value:
            return format_report_response(session, existing)
        raise InterviewServiceError(
            f"Cannot complete interview with status '{session['status']}'.",
            status_code=409,
        )

    questions = await db.select(
        "interview_questions",
        filters={"interview_id": f"eq.{interview_id}"},
        order="question_order.asc",
    )
    answers = await db.select(
        "interview_answers",
        filters={"interview_id": f"eq.{interview_id}"},
    )
    answers_by_q = {a["question_id"]: a.get("transcript_text", "") for a in answers}

    resume_analysis: dict[str, Any] = {}
    jd_analysis: dict[str, Any] = {}
    if session.get("resume_id"):
        resume = await db.select_one(
            "resumes", filters={"id": f"eq.{session['resume_id']}", "user_id": f"eq.{user_id}"}
        )
        if resume:
            resume_analysis = resume.get("extracted_data") or {}
    if session.get("job_description_id"):
        jd = await db.select_one(
            "job_descriptions",
            filters={"id": f"eq.{session['job_description_id']}", "user_id": f"eq.{user_id}"},
        )
        if jd:
            jd_analysis = (jd.get("analysis_data") or {}).get("jd_analysis") or {}

    try:
        evaluation = await evaluate_interview(
            groq,
            job_title=session["job_title"],
            candidate_name=session["candidate_name"],
            resume_analysis=resume_analysis,
            jd_analysis=jd_analysis,
            questions=questions,
            answers_by_question_id=answers_by_q,
        )
    except GroqProviderError as exc:
        raise InterviewServiceError(
            f"Evaluation failed: {exc.message} Your interview answers are safely preserved.",
            status_code=502,
        ) from exc

    report_payload = {
        "interview_id": interview_id,
        "overall_score": evaluation["overall_score"],
        "grade": evaluation["grade"],
        "category_scores": evaluation["category_scores"],
        "strengths": evaluation["strengths"],
        "improvements": evaluation["improvements"],
        "recommendations": evaluation["recommendations"],
        "question_feedback": evaluation["question_feedback"],
        "resume_jd_summary": evaluation["resume_jd_summary"],
        "limitations": evaluation["limitations"],
    }

    existing_report = await db.select_one(
        "interview_reports", filters={"interview_id": f"eq.{interview_id}"}
    )
    if existing_report:
        saved_rows = await db.update(
            "interview_reports",
            filters={"interview_id": f"eq.{interview_id}"},
            payload=report_payload,
        )
    else:
        saved_rows = await db.insert("interview_reports", report_payload)

    saved_report = saved_rows[0]

    # Mark interview completed ONLY after report persistence succeeded
    updated_sessions = await db.update(
        "interview_sessions",
        filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
        payload={
            "status": InterviewStatus.COMPLETED.value,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    await cleanup_avatar_agent_safely(bey, settings, session)
    return format_report_response(updated_sessions[0], saved_report)


async def get_interview_report(
    *,
    db: SupabaseGateway,
    user_id: str,
    interview_id: str,
) -> dict[str, Any]:
    session = await get_owned_interview(db, user_id, interview_id)
    report = await db.select_one(
        "interview_reports", filters={"interview_id": f"eq.{interview_id}"}
    )
    if not report:
        raise InterviewServiceError(
            "No report exists for this interview yet. Complete the interview to generate one.",
            status_code=404,
        )
    return format_report_response(session, report)


def format_report_response(session: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    overall = report.get("overall_score")
    return {
        "id": report.get("id"),
        "interview_id": session["id"],
        "candidate_name": session["candidate_name"],
        "job_title": session["job_title"],
        "interview_date": session.get("completed_at") or session.get("created_at"),
        "status": session["status"],
        "overall_score": float(overall) if overall is not None else None,
        "grade": report.get("grade") or "N/A",
        "score_available": overall is not None,
        "category_scores": report.get("category_scores") or {},
        "resume_jd_summary": report.get("resume_jd_summary") or {},
        "strengths": report.get("strengths") or [],
        "improvements": report.get("improvements") or [],
        "question_feedback": report.get("question_feedback") or [],
        "recommendations": report.get("recommendations") or [],
        "limitations": report.get("limitations") or [],
        "disclaimer": (
            "This report is for interview practice only and is not a hiring or rejection decision. "
            "Sample improved answers are AI-generated examples."
        ),
        "is_demo": False,
    }
