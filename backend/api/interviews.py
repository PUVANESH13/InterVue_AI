"""Interview session lifecycle API routes."""

from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.config import Settings, get_settings
from backend.core.security import AuthenticatedUser, get_current_user
from backend.database.supabase import SupabaseClientError, SupabaseGateway, get_supabase_gateway
from backend.providers.beyond_presence.client import (
    BeyondPresenceClient,
    BeyondPresenceError,
    get_beyond_presence_client,
)
from backend.providers.groq_client import GroqClient, get_groq_client
from backend.schemas.interview import (
    CreateInterviewRequest,
    PrepareAvatarRequest,
    SubmitAnswerRequest,
    SyncTranscriptRequest,
)
from backend.services.interview_service import (
    InterviewServiceError,
    cancel_interview,
    cleanup_avatar_agent_safely,
    create_interview_with_questions,
    get_owned_interview,
    prepare_avatar_session,
    start_interview,
    submit_answer,
    sync_beyond_presence_transcripts,
)
from backend.services.report_service import complete_and_generate_report

router = APIRouter(prefix="/api/v1/interviews", tags=["interviews"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_interview(
    body: CreateInterviewRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
    groq: GroqClient = Depends(get_groq_client),
) -> dict:
    try:
        return await create_interview_with_questions(
            db=db,
            groq=groq,
            settings=settings,
            user_id=user.id,
            resume_id=body.resume_id,
            job_description_id=body.job_description_id,
            candidate_name=body.candidate_name,
            job_title=body.job_title,
            question_count=body.question_count,
        )
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.get("")
async def list_interviews(
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> list[dict]:
    try:
        sessions = await db.select(
            "interview_sessions",
            filters={"user_id": f"eq.{user.id}"},
            order="created_at.desc",
        )
        results = []
        for s in sessions:
            report = await db.select_one(
                "interview_reports",
                filters={"interview_id": f"eq.{s['id']}"},
                columns="id,overall_score,grade",
            )
            results.append(
                {
                    **s,
                    "has_report": report is not None,
                    "overall_score": report.get("overall_score") if report else None,
                    "grade": report.get("grade") if report else None,
                }
            )
        return results
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.get("/{interview_id}")
async def get_interview_detail(
    interview_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    try:
        session = await get_owned_interview(db, user.id, interview_id)
        questions = await db.select(
            "interview_questions",
            filters={"interview_id": f"eq.{interview_id}"},
            order="question_order.asc",
        )
        answers = await db.select(
            "interview_answers",
            filters={"interview_id": f"eq.{interview_id}"},
            order="created_at.asc",
        )
        report = await db.select_one(
            "interview_reports",
            filters={"interview_id": f"eq.{interview_id}"},
            columns="id,overall_score,grade,created_at",
        )
        return {
            "session": session,
            "questions": questions,
            "answers": answers,
            "report_summary": report,
        }
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.post("/{interview_id}/prepare")
async def prepare_interview(
    interview_id: str,
    body: PrepareAvatarRequest = PrepareAvatarRequest(),
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
    bey: BeyondPresenceClient = Depends(get_beyond_presence_client),
) -> dict:
    try:
        return await prepare_avatar_session(
            db=db,
            bey=bey,
            settings=settings,
            user_id=user.id,
            interview_id=interview_id,
            avatar_id=body.avatar_id,
            use_default_agent=body.use_default_agent,
        )
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.post("/{interview_id}/start")
async def start_interview_route(
    interview_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    try:
        session = await start_interview(db=db, user_id=user.id, interview_id=interview_id)
        return {"session": session}
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.post("/{interview_id}/answers")
async def submit_answer_route(
    interview_id: str,
    body: SubmitAnswerRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
    groq: GroqClient = Depends(get_groq_client),
) -> dict:
    try:
        return await submit_answer(
            db=db,
            groq=groq,
            settings=settings,
            user_id=user.id,
            interview_id=interview_id,
            question_id=body.question_id,
            transcript_text=body.transcript_text,
            request_followup=body.request_followup,
        )
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.post("/{interview_id}/sync-transcripts")
async def sync_transcripts_route(
    interview_id: str,
    body: SyncTranscriptRequest = SyncTranscriptRequest(),
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
    bey: BeyondPresenceClient = Depends(get_beyond_presence_client),
) -> dict:
    try:
        return await sync_beyond_presence_transcripts(
            db=db,
            bey=bey,
            user_id=user.id,
            interview_id=interview_id,
            conversation_id=body.conversation_id,
        )
    except (InterviewServiceError, BeyondPresenceError) as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.post("/{interview_id}/cancel")
async def cancel_interview_route(
    interview_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
    bey: BeyondPresenceClient = Depends(get_beyond_presence_client),
) -> dict:
    try:
        session = await cancel_interview(
            db=db, bey=bey, settings=settings, user_id=user.id, interview_id=interview_id
        )
        return {"session": session}
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.post("/{interview_id}/complete")
async def complete_interview_route(
    interview_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
    groq: GroqClient = Depends(get_groq_client),
    bey: BeyondPresenceClient = Depends(get_beyond_presence_client),
) -> dict:
    try:
        return await complete_and_generate_report(
            db=db,
            groq=groq,
            bey=bey,
            settings=settings,
            user_id=user.id,
            interview_id=interview_id,
        )
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.delete("/{interview_id}")
async def delete_interview(
    interview_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
    bey: BeyondPresenceClient = Depends(get_beyond_presence_client),
) -> dict:
    try:
        session = await get_owned_interview(db, user.id, interview_id)
        await cleanup_avatar_agent_safely(bey, settings, session)
        await db.delete(
            "interview_sessions",
            filters={"id": f"eq.{interview_id}", "user_id": f"eq.{user.id}"},
        )
        return {"message": "Interview and associated records deleted.", "id": interview_id}
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc
