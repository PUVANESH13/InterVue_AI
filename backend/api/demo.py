"""Isolated HR / Manager demo endpoints (no auth required, zero real candidate data)."""

from fastapi import APIRouter

from backend.services.demo_service import build_demo_payload

router = APIRouter(prefix="/api/v1/demo", tags=["demo"])


@router.post("")
async def create_demo() -> dict:
    return build_demo_payload()


@router.get("")
async def get_demo() -> dict:
    return build_demo_payload()
