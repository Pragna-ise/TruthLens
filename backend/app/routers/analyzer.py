"""
TruthLens 2.0 Event / Claim Analyzer Router (Repaired)
------------------------------------------------------
Eliminates the legacy `all_fc[0]` fallback bug where unmatched user queries were
silently evaluated against the first PIB record in the list.
Delegates strictly to `verification_service` with explicit no-match abstention.
"""

from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..services.verification_service import verification_service

router = APIRouter(tags=["Event Analyzer (Repaired)"])


class EventAnalysisRequest(BaseModel):
    event_query: str = Field(..., min_length=3, max_length=4000, description="Claim, headline, or news statement to verify")
    language: str = Field("auto", description="Language hint: 'auto', 'en', or 'kn'")


@router.post("/analyze-event")
def analyze_custom_event(req: EventAnalysisRequest) -> Dict[str, Any]:
    lang = req.language.lower()
    if lang == "all":
        lang = "auto"
    return verification_service.verify_text(
        input_text=req.event_query,
        language_hint=lang,
        input_type="text",
    )
