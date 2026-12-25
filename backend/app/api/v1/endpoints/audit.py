"""
API v1: Broadcast Audit Endpoint (Repaired — Delegates to Real Evidence Engine)
"""

from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ....services.history_service import history_service
from ....services.triage_service import triage_service

router = APIRouter()


class BroadcastAuditRequest(BaseModel):
    video_title: str = Field(..., min_length=3, max_length=500)
    channel: str = Field("Unspecified Source", max_length=120)
    language: str = Field("auto")
    transcript_text: str | None = Field(default=None, max_length=6000)
    chyron_text: str | None = Field(default=None, max_length=500)
    video_url: str | None = Field(default=None, max_length=2048)


@router.post("/analyze", summary="Verify broadcast title/chyron/transcript against real evidence")
async def analyze_broadcast_endpoint(payload: BroadcastAuditRequest) -> Dict[str, Any]:
    report = triage_service.audit_broadcast(
        video_title=payload.video_title,
        channel=payload.channel,
        language=payload.language,
        transcript_text=payload.transcript_text,
        chyron_text=payload.chyron_text,
        video_url=payload.video_url,
    )
    return history_service.save_investigation(report)
