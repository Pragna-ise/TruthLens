"""
TruthLens 2.0 Kannada Language Processing Service (Repaired)
------------------------------------------------------------
Replaces the hardcoded stub that returned a single static Kannada sentence.
Delegates to `multilingual_service` and `claim_service` for real Unicode normalization,
Kannada/English detection, atomic claim extraction, and honest ASR availability status.
"""

from __future__ import annotations

from typing import Any, Dict, List
from .claim_service import claim_service
from .multilingual_service import multilingual_service


class AI4BharatKannadaService:
    """Genuine Kannada text normalization, claim extraction, and honest ASR status."""

    def normalize_kannada_text(self, text: str) -> str:
        return multilingual_service.normalize_text(text)

    def extract_kannada_claims(self, transcript: str, chyron: str = "") -> List[Dict[str, Any]]:
        combined = f"{chyron}. {transcript}".strip(" .")
        extracted = claim_service.extract_claims(combined)
        return extracted["claims"]

    def get_status(self) -> Dict[str, Any]:
        return multilingual_service.get_asr_status()


ai4bharat_kannada_service = AI4BharatKannadaService()
