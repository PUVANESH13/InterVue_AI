"""Resume upload, validation, parsing, and private storage endpoints."""

import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from backend.core.config import Settings, get_settings
from backend.core.logging import logger
from backend.core.security import AuthenticatedUser, get_current_user
from backend.database.supabase import SupabaseClientError, SupabaseGateway, get_supabase_gateway
from backend.schemas.resume import ResumeUploadResponse
from backend.services.resume_parser import CONTENT_TYPES, ResumeParseError, parse_resume

router = APIRouter(prefix="/api/v1/resumes", tags=["resumes"])


@router.post("", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> ResumeUploadResponse:
    file_bytes = await file.read()
    try:
        safe_name, file_type, extracted_text = parse_resume(
            file.filename or "resume",
            file_bytes,
            settings.max_resume_size_bytes,
        )
    except ResumeParseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    resume_id = str(uuid.uuid4())
    storage_path = f"{user.id}/{resume_id}_{safe_name}"

    try:
        await db.upload_file(storage_path, file_bytes, CONTENT_TYPES[file_type])
    except SupabaseClientError as exc:
        logger.warning("Private resume storage upload failed (status=%s)", exc.status_code)
        raise HTTPException(
            status_code=502,
            detail="Could not store the resume file in private storage. Please check Supabase Storage bucket setup.",
        ) from exc

    try:
        rows = await db.insert(
            "resumes",
            {
                "id": resume_id,
                "user_id": user.id,
                "file_name": safe_name,
                "file_type": file_type,
                "storage_path": storage_path,
                "extracted_text": extracted_text,
                "extracted_data": {},
            },
        )
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail="Could not save resume metadata.") from exc

    row = rows[0]
    return ResumeUploadResponse(
        id=row["id"],
        file_name=row["file_name"],
        file_type=row["file_type"],
        storage_path=row["storage_path"],
        char_count=len(extracted_text),
        preview_text=extracted_text[:400],
        extracted_data=row.get("extracted_data") or {},
    )


@router.get("")
async def list_resumes(
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> list[dict]:
    try:
        return await db.select(
            "resumes",
            filters={"user_id": f"eq.{user.id}"},
            columns="id,file_name,file_type,created_at,extracted_data",
            order="created_at.desc",
        )
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc


@router.get("/{resume_id}")
async def get_resume(
    resume_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: SupabaseGateway = Depends(get_supabase_gateway),
) -> dict:
    try:
        resume = await db.select_one(
            "resumes",
            filters={"id": f"eq.{resume_id}", "user_id": f"eq.{user.id}"},
            columns="id,file_name,file_type,extracted_data,created_at",
        )
    except SupabaseClientError as exc:
        raise HTTPException(status_code=502, detail=exc.message) from exc
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume
