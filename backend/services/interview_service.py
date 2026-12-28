"""Interview session lifecycle management, Beyond Presence orchestration, and answer handling."""

from datetime import datetime, timezone
from typing import Any

from backend.core.config import Settings
from backend.core.logging import logger
from backend.database.supabase import SupabaseGateway
from backend.providers.beyond_presence.client import BeyondPresenceClient, BeyondPresenceError
from backend.providers.groq_client import GroqClient, GroqProviderError
from backend.schemas.interview import InterviewStatus
from backend.services.question_generator import decide_follow_up, generate_interview_questions

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    InterviewStatus.CREATED.value: {
        InterviewStatus.PREPARING.value,
        InterviewStatus.READY.value,
        InterviewStatus.CANCELLED.value,
        InterviewStatus.FAILED.value,
    },
    InterviewStatus.PREPARING.value: {
        InterviewStatus.READY.value,
        InterviewStatus.CANCELLED.value,
        InterviewStatus.FAILED.value,
    },
    InterviewStatus.READY.value: {
        InterviewStatus.IN_PROGRESS.value,
        InterviewStatus.PREPARING.value,
        InterviewStatus.CANCELLED.value,
        InterviewStatus.FAILED.value,
    },
    InterviewStatus.IN_PROGRESS.value: {
        InterviewStatus.COMPLETED.value,
        InterviewStatus.CANCELLED.value,
        InterviewStatus.FAILED.value,
    },
    InterviewStatus.COMPLETED.value: set(),
    InterviewStatus.CANCELLED.value: set(),
    InterviewStatus.FAILED.value: {
        InterviewStatus.PREPARING.value,
        InterviewStatus.CANCELLED.value,
    },
}


class InterviewServiceError(Exception):
    """Domain error for invalid state transitions, ownership issues, or duplicates."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_transition(current_status: str, target_status: str) -> None:
    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if target_status not in allowed:
        raise InterviewServiceError(
            f"Cannot move interview from '{current_status}' to '{target_status}'.",
            status_code=409,
        )


def build_interviewer_system_prompt(
    *,
    candidate_name: str,
    job_title: str,
    questions: list[dict[str, Any]],
    max_followups: int,
) -> str:
    """Build a focused, factual system prompt for the Beyond Presence managed agent."""
    numbered = "\n".join(
        f"{idx + 1}. [{q.get('category', 'general')}] {q.get('question_text', '')}"
        for idx, q in enumerate(questions)
    )
    return (
        f"You are a polite, professional mock interviewer conducting a practice interview "
        f"with {candidate_name} for the target role of {job_title}.\n"
        f"RULES:\n"
        f"- This is a practice interview, NOT a hiring decision.\n"
        f"- Ask ONE question at a time and wait for the candidate to finish speaking.\n"
        f"- Follow the interview question plan below in order. You may ask at most {max_followups} short follow-up questions across the whole interview when an answer is vague or incomplete.\n"
        f"- Do not invent resume facts or judge accent or facial expressions.\n"
        f"- Speak warmly, concisely, and naturally.\n\n"
        f"QUESTION PLAN:\n{numbered}\n\n"
        f"After the final question is answered, thank {candidate_name} and tell them they can click 'End & Evaluate Interview' to view their report."
    )


async def get_owned_interview(db: SupabaseGateway, user_id: str, interview_id: str) -> dict[str, Any]:
    session = await db.select_one(
        "interview_sessions",
        filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
    )
    if not session:
        raise InterviewServiceError("Interview session not found.", status_code=404)
    return session


async def create_interview_with_questions(
    *,
    db: SupabaseGateway,
    groq: GroqClient,
    settings: Settings,
    user_id: str,
    resume_id: str,
    job_description_id: str,
    candidate_name: str,
    job_title: str,
    question_count: int,
) -> dict[str, Any]:
    """Verify ownership, generate 15-25 personalized questions, and persist session."""
    resume = await db.select_one(
        "resumes", filters={"id": f"eq.{resume_id}", "user_id": f"eq.{user_id}"}
    )
    if not resume:
        raise InterviewServiceError("Resume not found or access denied.", status_code=404)

    jd = await db.select_one(
        "job_descriptions",
        filters={"id": f"eq.{job_description_id}", "user_id": f"eq.{user_id}"},
    )
    if not jd:
        raise InterviewServiceError("Job description not found or access denied.", status_code=404)

    analysis_data = jd.get("analysis_data") or {}
    resume_analysis = resume.get("extracted_data") or analysis_data.get("resume_analysis") or {}
    jd_analysis = analysis_data.get("jd_analysis") or {}
    match_summary = analysis_data.get("match_summary") or {}

    try:
        questions = await generate_interview_questions(
            groq,
            job_title=job_title,
            candidate_name=candidate_name,
            resume_analysis=resume_analysis,
            jd_analysis=jd_analysis,
            match_summary=match_summary,
            question_count=question_count,
            min_questions=settings.min_interview_questions,
            max_questions=settings.max_interview_questions,
        )
    except (GroqProviderError, ValueError) as exc:
        raise InterviewServiceError(str(exc), status_code=502) from exc

    # Total budget includes generated questions + up to max_followup_questions
    budget = len(questions) + settings.max_followup_questions
    inserted_sessions = await db.insert(
        "interview_sessions",
        {
            "user_id": user_id,
            "resume_id": resume_id,
            "job_description_id": job_description_id,
            "candidate_name": candidate_name.strip(),
            "job_title": job_title.strip(),
            "status": InterviewStatus.CREATED.value,
            "question_limit": budget,
            "current_question_index": 0,
            "followup_count": 0,
            "metadata": {"base_question_count": len(questions), "max_followups": settings.max_followup_questions},
        },
    )
    session = inserted_sessions[0]
    interview_id = session["id"]

    question_rows = [
        {
            "interview_id": interview_id,
            "question_order": q["question_order"],
            "question_text": q["question_text"],
            "category": q["category"],
            "difficulty": q["difficulty"],
            "metadata": q.get("metadata") or {},
        }
        for q in questions
    ]
    saved_questions = await db.insert("interview_questions", question_rows)
    return {"session": session, "questions": saved_questions}


async def prepare_avatar_session(
    *,
    db: SupabaseGateway,
    bey: BeyondPresenceClient,
    settings: Settings,
    user_id: str,
    interview_id: str,
    avatar_id: str | None = None,
    use_default_agent: bool = False,
) -> dict[str, Any]:
    """Create or attach a Beyond Presence managed agent for this interview."""
    session = await get_owned_interview(db, user_id, interview_id)
    validate_transition(session["status"], InterviewStatus.PREPARING.value)

    await db.update(
        "interview_sessions",
        filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
        payload={"status": InterviewStatus.PREPARING.value},
    )

    questions = await db.select(
        "interview_questions",
        filters={"interview_id": f"eq.{interview_id}"},
        order="question_order.asc",
    )
    if not questions:
        await db.update(
            "interview_sessions",
            filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
            payload={"status": InterviewStatus.FAILED.value},
        )
        raise InterviewServiceError("No interview questions found for this session.", status_code=400)

    first_question = questions[0]["question_text"]
    greeting = (
        f"Hello {session['candidate_name']}! Welcome to your InterVue AI practice interview "
        f"for the {session['job_title']} role. Let's begin with our first question: {first_question}"
    )

    try:
        if use_default_agent and settings.beyond_presence_default_agent_id:
            agent = await bey.get_agent(settings.beyond_presence_default_agent_id)
            agent_id = agent["id"]
            embed_url = bey.build_embed_url(agent_id)
            is_disposable = False
        else:
            system_prompt = build_interviewer_system_prompt(
                candidate_name=session["candidate_name"],
                job_title=session["job_title"],
                questions=questions,
                max_followups=settings.max_followup_questions,
            )
            agent = await bey.create_agent(
                name=f"InterVue - {session['job_title'][:40]}",
                system_prompt=system_prompt,
                greeting=greeting,
                avatar_id=avatar_id,
                language="en",
            )
            agent_id = agent["id"]
            embed_url = agent["embed_url"]
            is_disposable = True
    except BeyondPresenceError as exc:
        await db.update(
            "interview_sessions",
            filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
            payload={
                "status": InterviewStatus.FAILED.value,
                "metadata": {**(session.get("metadata") or {}), "last_error": exc.message},
            },
        )
        raise InterviewServiceError(exc.message, status_code=exc.status_code) from exc

    updated_rows = await db.update(
        "interview_sessions",
        filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
        payload={
            "status": InterviewStatus.READY.value,
            "provider_session_id": agent_id,
            "provider_embed_url": embed_url,
            "metadata": {
                **(session.get("metadata") or {}),
                "disposable_agent": is_disposable,
                "avatar_provider": "beyond_presence",
                "embed_mode": "managed_agent_iframe",
            },
        },
    )
    return {
        "session": updated_rows[0],
        "agent_id": agent_id,
        "embed_url": embed_url,
        "first_question": first_question,
    }


async def start_interview(
    *,
    db: SupabaseGateway,
    user_id: str,
    interview_id: str,
) -> dict[str, Any]:
    """Transition a READY interview (with verified avatar session) to IN_PROGRESS."""
    session = await get_owned_interview(db, user_id, interview_id)
    validate_transition(session["status"], InterviewStatus.IN_PROGRESS.value)

    if not session.get("provider_session_id") or not session.get("provider_embed_url"):
        raise InterviewServiceError(
            "Avatar session is not ready yet. Please prepare the Beyond Presence avatar before starting.",
            status_code=400,
        )

    updated = await db.update(
        "interview_sessions",
        filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
        payload={
            "status": InterviewStatus.IN_PROGRESS.value,
            "started_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    return updated[0]


async def submit_answer(
    *,
    db: SupabaseGateway,
    groq: GroqClient,
    settings: Settings,
    user_id: str,
    interview_id: str,
    question_id: str,
    transcript_text: str,
    request_followup: bool = True,
) -> dict[str, Any]:
    """Store a candidate transcript answer (preventing duplicates) and optionally generate a follow-up."""
    session = await get_owned_interview(db, user_id, interview_id)
    if session["status"] not in {InterviewStatus.IN_PROGRESS.value, InterviewStatus.READY.value}:
        raise InterviewServiceError(
            f"Cannot submit answers while interview status is '{session['status']}'.",
            status_code=409,
        )

    cleaned = transcript_text.strip()
    if not cleaned:
        raise InterviewServiceError(
            "Transcript is empty. Please repeat your answer or skip if speech was not recognized.",
            status_code=400,
        )

    question = await db.select_one(
        "interview_questions",
        filters={"id": f"eq.{question_id}", "interview_id": f"eq.{interview_id}"},
    )
    if not question:
        raise InterviewServiceError("Question not found in this interview.", status_code=404)

    existing_answer = await db.select_one(
        "interview_answers",
        filters={"interview_id": f"eq.{interview_id}", "question_id": f"eq.{question_id}"},
    )
    if existing_answer:
        raise InterviewServiceError(
            "An answer has already been submitted for this question.",
            status_code=409,
        )

    saved_answers = await db.insert(
        "interview_answers",
        {
            "interview_id": interview_id,
            "question_id": question_id,
            "transcript_text": cleaned,
        },
    )

    all_questions = await db.select(
        "interview_questions",
        filters={"interview_id": f"eq.{interview_id}"},
        order="question_order.asc",
    )

    followup_question = None
    followup_reason = "Follow-up skipped."
    followups_used = int(session.get("followup_count") or 0)
    remaining_budget = int(session.get("question_limit") or settings.max_interview_questions) - len(all_questions)

    if request_followup and settings.groq_configured:
        try:
            decision = await decide_follow_up(
                groq,
                job_title=session["job_title"],
                current_question=question["question_text"],
                candidate_answer=cleaned,
                previous_questions=[q["question_text"] for q in all_questions],
                followups_used=followups_used,
                max_followups=settings.max_followup_questions,
                remaining_budget=remaining_budget,
            )
            followup_reason = decision.reason
            if decision.should_follow_up and decision.followup_question:
                next_order = max(q["question_order"] for q in all_questions) + 1
                inserted = await db.insert(
                    "interview_questions",
                    {
                        "interview_id": interview_id,
                        "question_order": next_order,
                        "question_text": decision.followup_question,
                        "category": "follow_up",
                        "difficulty": decision.difficulty,
                        "metadata": {"parent_question_id": question_id, "reason": decision.reason},
                    },
                )
                followup_question = inserted[0]
                followups_used += 1
        except GroqProviderError as exc:
            logger.warning("Follow-up decision failed gracefully: %s", exc.message)
            followup_reason = "Could not generate follow-up right now; continuing with planned questions."

    await db.update(
        "interview_sessions",
        filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
        payload={
            "current_question_index": int(session.get("current_question_index") or 0) + 1,
            "followup_count": followups_used,
        },
    )

    return {
        "answer": saved_answers[0],
        "followup_question": followup_question,
        "followup_reason": followup_reason,
    }


async def sync_beyond_presence_transcripts(
    *,
    db: SupabaseGateway,
    bey: BeyondPresenceClient,
    user_id: str,
    interview_id: str,
    conversation_id: str | None = None,
) -> dict[str, Any]:
    """Pull real transcript messages from Beyond Presence Conversations API if available."""
    session = await get_owned_interview(db, user_id, interview_id)
    agent_id = session.get("provider_session_id")
    if not agent_id:
        raise InterviewServiceError("No Beyond Presence agent is linked to this interview.", status_code=400)

    target_conv_id = conversation_id or session.get("provider_conversation_id")
    if not target_conv_id:
        conversations = await bey.list_conversations(agent_id=agent_id, limit=5)
        if not conversations:
            return {"synced_count": 0, "conversation_id": None, "messages": [], "note": "No Beyond Presence conversation recorded yet."}
        target_conv_id = conversations[0].get("id")

    if not target_conv_id:
        return {"synced_count": 0, "conversation_id": None, "messages": [], "note": "Conversation ID unavailable."}

    messages = await bey.get_conversation_messages(str(target_conv_id))
    user_messages = [
        str(m.get("message") or m.get("content") or m.get("text") or "").strip()
        for m in messages
        if isinstance(m, dict)
        and str(m.get("sender") or m.get("role") or "").lower() in {"user", "candidate"}
        and str(m.get("message") or m.get("content") or m.get("text") or "").strip()
    ]

    questions = await db.select(
        "interview_questions",
        filters={"interview_id": f"eq.{interview_id}"},
        order="question_order.asc",
    )
    existing_answers = await db.select(
        "interview_answers",
        filters={"interview_id": f"eq.{interview_id}"},
    )
    answered_q_ids = {a["question_id"] for a in existing_answers}
    unanswered_questions = [q for q in questions if q["id"] not in answered_q_ids]

    synced = 0
    for q, text in zip(unanswered_questions, user_messages[len(existing_answers) :]):
        await db.insert(
            "interview_answers",
            {
                "interview_id": interview_id,
                "question_id": q["id"],
                "transcript_text": text,
            },
        )
        synced += 1

    await db.update(
        "interview_sessions",
        filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
        payload={"provider_conversation_id": str(target_conv_id)},
    )
    return {
        "synced_count": synced,
        "conversation_id": str(target_conv_id),
        "messages_count": len(messages),
        "user_utterances_count": len(user_messages),
    }


async def cleanup_avatar_agent_safely(bey: BeyondPresenceClient, settings: Settings, session: dict[str, Any]) -> None:
    """Delete disposable per-interview agent if configured; never mask primary result."""
    meta = session.get("metadata") or {}
    agent_id = session.get("provider_session_id")
    if settings.beyond_presence_cleanup_agents and meta.get("disposable_agent") and agent_id:
        try:
            await bey.delete_agent(agent_id)
        except BeyondPresenceError as exc:
            logger.warning("Disposable Beyond Presence agent cleanup failed: %s", exc.message)


async def cancel_interview(
    *,
    db: SupabaseGateway,
    bey: BeyondPresenceClient,
    settings: Settings,
    user_id: str,
    interview_id: str,
) -> dict[str, Any]:
    """Safely end/cancel an interview early while preserving partial answers."""
    session = await get_owned_interview(db, user_id, interview_id)
    if session["status"] == InterviewStatus.CANCELLED.value:
        return session
    validate_transition(session["status"], InterviewStatus.CANCELLED.value)
    updated = await db.update(
        "interview_sessions",
        filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user_id}"},
        payload={
            "status": InterviewStatus.CANCELLED.value,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    await cleanup_avatar_agent_safely(bey, settings, session)
    return updated[0]
