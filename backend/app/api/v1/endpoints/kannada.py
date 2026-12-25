"""
API v1: Kannada Language Processing Endpoints (Repaired)
Replaces hardcoded static Kannada transcript stub with real normalization,
claim extraction, and honest ASR availability reporting.
"""

from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ....services.ai4bharat_kannada_service import ai4bharat_kannada_service
from ....services.multilingual_service import multilingual_service

router = APIRouter()


class KannadaTextRequest(BaseModel):
    text: str = Field(..., min_length=2, max_length=4000)


@router.post("/extract-claims", summary="Normalize Kannada/bilingual text and extract atomic claims")
async def extract_kannada_claims(req: KannadaTextRequest) -> Dict[str, Any]:
    normalized = ai4bharat_kannada_service.normalize_kannada_text(req.text)
    lang = multilingual_service.detect_language(normalized)
    claims = ai4bharat_kannada_service.extract_kannada_claims(normalized)
    return {"normalized_text": normalized, "detected_language": lang, "claims": claims}


@router.get("/status", summary="Honest Kannada text & ASR runtime status")
async def get_kannada_status() -> Dict[str, Any]:
    return ai4bharat_kannada_service.get_status()
