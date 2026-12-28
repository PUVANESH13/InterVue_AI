"""Interview report retrieval endpoint."""

from fastapi import APIRouter, Depends, HTTPException

from backend.core.security import AuthenticatedUser, get_current_user
from backend.database.supabase import SupabaseClientError, SupabaseGateway, get_supabase_gateway
from backend.schemas.evaluation import ReportResponse
from backend.services.interview_service import InterviewServiceError
from backend.services.report_service import get_interview_report

router = APIRouter(prefix="/api/v1/interviews", tags=["reports"])


@router.get("/{interview_id}/report", response_model=ReportResponse)
async def get_report(
    interview_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    try:
        return await get_interview_report(db=db, user_id=user.id, interview_id=interview_id)
    except InterviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc
