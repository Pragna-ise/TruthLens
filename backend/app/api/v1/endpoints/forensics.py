"""
API v1: Multimodal Capabilities & Verified Research Audit Endpoint (Repaired)
Removes hardcoded fake deepfake/lip-sync scores and unsubstantiated `corpus_480` dumps.
"""

from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter

from ....services.audio_analysis_service import audio_analysis_service
from ....services.image_analysis_service import image_analysis_service
from ....services.video_analysis_service import video_analysis_service

router = APIRouter()


@router.get("/capabilities", summary="Honest multimodal analysis capabilities (zero simulated forensics)")
async def get_multimodal_capabilities() -> Dict[str, Any]:
    return {
        "image": image_analysis_service.get_capabilities(),
        "audio": audio_analysis_service.get_capabilities(),
        "video": video_analysis_service.get_capabilities(),
        "deepfake_detection_status": "not_implemented",
        "policy": "TruthLens 2.0 does not output fabricated deepfake, face-synthesis, or vocoder scores.",
    }
