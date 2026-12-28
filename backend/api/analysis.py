"""Resume & JD analysis endpoint."""

from fastapi import APIRouter, Depends, HTTPException

from backend.core.security import AuthenticatedUser, get_current_user
from backend.database.supabase import SupabaseClientError, SupabaseGateway, get_supabase_gateway
from backend.providers.groq_client import GroqClient, GroqProviderError, get_groq_client
from backend.schemas.resume import AnalysisRequest, AnalysisResponse
from backend.services.analysis_service import analyse_resume_and_jd

router = APIRouter(prefix="/api/v1/analysis", tags=["analysis"])


@router.post("", response_model=AnalysisResponse)
async def run_analysis(
    body: AnalysisRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
    groq: GroqClient = Depends(get_groq_client),
) -> AnalysisResponse:
    jd_text = body.description_text.strip()
    if not jd_text:
        raise HTTPException(status_code=400, detail="Job description text cannot be empty.")

    try:
        resume = await db.select_one(
            "resumes",
            filters={"id": f"eq.{body.resume_id}", "user_id": f"eq.{user.id}"},
        )
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found or access denied.")

    try:
        analysis = await analyse_resume_and_jd(
            groq,
            job_title=body.job_title.strip(),
            resume_text=resume.get("extracted_text", ""),
            jd_text=jd_text,
        )
    except GroqProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    try:
        # Persist factual extracted resume analysis
        await db.update(
            "resumes",
            filters={"id": f"eq.{body.resume_id}", "user_id": f"eq.{user.id}"},
            payload={"extracted_data": analysis["resume_analysis"]},
        )
        # Persist JD and combined analysis
        jd_rows = await db.insert(
            "job_descriptions",
            {
                "user_id": user.id,
                "job_title": body.job_title.strip(),
                "description_text": jd_text,
                "analysis_data": {
                    "jd_analysis": analysis["jd_analysis"],
                    "match_summary": analysis["match_summary"],
                    "resume_analysis": analysis["resume_analysis"],
                },
            },
        )
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail="Could not save analysis results.") from exc

    return AnalysisResponse(
        job_description_id=jd_rows[0]["id"],
        resume_id=body.resume_id,
        job_title=body.job_title.strip(),
        resume_analysis=analysis["resume_analysis"],
        jd_analysis=analysis["jd_analysis"],
        match_summary=analysis["match_summary"],
    )
