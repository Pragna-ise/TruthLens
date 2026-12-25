"""
TruthLens 2.0 Triage Adapter (Repaired — Zero Fabricated Verdicts)
------------------------------------------------------------------
Replaces the legacy keyword-branch simulation (`triage_service.py`) by delegating
strictly to the real Evidence Intelligence Engine (`verification_service`).
Never invents official citations, dates, confidence scores, or forensic biometrics.
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from .affective_service import affective_service
from .verification_service import verification_service


class TriageService:
    """Evidence-backed adapter replacing fabricated broadcast triage."""

    def audit_broadcast(
        self,
        video_title: str,
        channel: str,
        language: str = "auto",
        transcript_text: Optional[str] = None,
        chyron_text: Optional[str] = None,
        video_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        parts = [p.strip() for p in (video_title, chyron_text, transcript_text) if p and p.strip()]
        combined = ". ".join(parts)
        result = verification_service.verify_text(
            input_text=combined,
            language_hint=language if language in ("en", "kn", "auto") else "auto",
            source_url=video_url,
            input_type="broadcast_text",
            title=video_title,
            metadata={"channel": channel, "chyron_text": chyron_text},
        )
        result["rhetoric_cues"] = affective_service.analyze_text_rhetoric(combined)
        return result


triage_service = TriageService()
