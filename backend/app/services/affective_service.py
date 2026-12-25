"""
TruthLens 2.0 Genuine Acoustic & Linguistic Tone Helper
-------------------------------------------------------
Replaces fabricated keyword-only pitch/loudness/facial-tension outputs.
- Computes real acoustic prosody (RMS energy, ZCR, spectral centroid, F0 variance)
  ONLY when an actual audio waveform file is supplied and librosa is available.
- Never fabricates acoustic, vocal, or facial biometrics from plain text.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger("truthlens.affective")

SENSATIONAL_LEXICON = {
    "breaking", "exclusive", "shocking", "exposed", "urgent", "alert",
    "unbelievable", "explosive", "massive", "bombshell", "must watch",
    "ಬ್ರೇಕಿಂಗ್", "ವಿಶೇಷ", "ಆಘಾತಕಾರಿ", "ತುರ್ತು",
}

ATTRIBUTION_LEXICON = {
    "according to", "reported", "statement", "official", "gazette",
    "data", "study", "confirmed", "clarified", "court", "ministry",
    "ಅಧಿಕೃತ", "ವರದಿ", "ಪ್ರಕಟಣೆ", "ಮಾಹಿತಿ", "ಸರ್ಕಾರ",
}


class AffectiveService:
    """Computes genuine acoustic features from audio files and transparent lexical tone cues from text."""

    def analyze_audio_prosody(self, audio_path: Path) -> Dict[str, Any]:
        """Extract genuine acoustic metrics from an audio file using librosa."""
        if not audio_path.exists():
            return {"available": False, "reason": "Audio file not found."}
        try:
            import librosa
            import numpy as np

            y, sr = librosa.load(str(audio_path), sr=16000, mono=True, duration=120.0)
            if y.size == 0:
                return {"available": False, "reason": "Audio waveform is empty."}

            rms = librosa.feature.rms(y=y)[0]
            mean_rms = float(np.mean(rms))
            loudness_db = float(20.0 * np.log10(max(mean_rms, 1e-6)))
            zcr = float(np.mean(librosa.feature.zero_crossing_rate(y=y)[0]))
            centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)[0]))

            # Fundamental frequency (F0) variance via yin (fast, deterministic)
            f0 = librosa.yin(y, fmin=60, fmax=400, sr=sr)
            voiced = f0[np.isfinite(f0) & (f0 > 65) & (f0 < 395)]
            pitch_std_hz = float(np.std(voiced)) if voiced.size >= 5 else None
            duration_sec = float(len(y) / sr)

            return {
                "available": True,
                "duration_seconds": round(duration_sec, 2),
                "sample_rate_hz": sr,
                "mean_rms_energy": round(mean_rms, 4),
                "mean_loudness_db": round(loudness_db, 2),
                "zero_crossing_rate": round(zcr, 4),
                "spectral_centroid_hz": round(centroid, 1),
                "pitch_std_hz": round(pitch_std_hz, 2) if pitch_std_hz is not None else None,
                "note": "Measured directly from uploaded audio signal via librosa; not a deepfake or authenticity detector.",
            }
        except Exception as exc:
            logger.warning("Audio prosody extraction failed: %s", exc)
            return {
                "available": False,
                "reason": f"Could not extract acoustic features ({type(exc).__name__}).",
            }

    def analyze_text_rhetoric(self, text: str) -> Dict[str, Any]:
        """
        Transparent lexical rhetoric indicators on text.
        Explicitly does NOT fabricate acoustic or facial biometrics.
        """
        clean = (text or "").strip()
        if not clean:
            return {
                "sensational_markers_found": [],
                "attribution_markers_found": [],
                "uppercase_ratio": 0.0,
                "exclamation_count": 0,
                "acoustic_prosody": None,
                "facial_analysis": None,
            }

        lower = clean.lower()
        sensational = sorted([t for t in SENSATIONAL_LEXICON if t in lower])
        attribution = sorted([t for t in ATTRIBUTION_LEXICON if t in lower])
        alpha_chars = [c for c in clean if c.isalpha()]
        upper_ratio = (
            sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)
            if alpha_chars
            else 0.0
        )

        return {
            "sensational_markers_found": sensational,
            "attribution_markers_found": attribution,
            "uppercase_ratio": round(upper_ratio, 3),
            "exclamation_count": clean.count("!"),
            "acoustic_prosody": None,
            "facial_analysis": None,
            "note": "Lexical cues only; no audio or facial signals were inferred from text.",
        }


affective_service = AffectiveService()
