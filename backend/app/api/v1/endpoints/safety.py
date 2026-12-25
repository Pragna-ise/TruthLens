"""
API v1: Public Incident Verification & Genuine Persisted Statistics (Repaired)
Removes hardcoded fake alerts stamped with today's date and hardcoded `/stats` counts.
"""

from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ....services.history_service import history_service
from ....services.verification_service import verification_service

router = APIRouter()


class SafetyIncidentQuery(BaseModel):
    incident_title: str = Field(..., min_length=3, max_length=1000)
    location: str = Field("India", max_length=120)


@router.post("/verify-incident", summary="Verify a public-safety claim using genuine evidence retrieval")
async def verify_incident(query: SafetyIncidentQuery) -> Dict[str, Any]:
    combined = f"{query.incident_title} (Location context: {query.location})"
    res = verification_service.verify_text(combined, input_type="incident_query", title=query.incident_title)
    return history_service.save_investigation(res)


@router.get("/stats", summary="Genuine persisted investigation statistics")
async def get_triage_stats() -> Dict[str, Any]:
    return history_service.get_summary_stats()
