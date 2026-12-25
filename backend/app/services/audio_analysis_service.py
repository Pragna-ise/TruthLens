"""
TruthLens 2.0 Audio Analysis & Speech Verification Service (Part 7)
-------------------------------------------------------------------
- Validates uploaded audio files and measures genuine acoustic features via librosa
  (duration, RMS energy, loudness dB, zero-crossing rate, spectral centroid, F0 variance).
- Attempts real local Whisper speech-to-text transcription (with timestamps and language ID).
- Reports honest `transcription_status: "unavailable"` when Whisper/PyTorch cannot load
  on the host (never fabricates transcripts or synthetic voice-clone scores).
- Verifies claims extracted from transcripts (or user-provided transcript context).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from .affective_service import affective_service
from .multilingual_service import multilingual_service
from .verification_service import verification_service

logger = logging.getLogger("truthlens.audio")


class AudioAnalysisService:
    """Genuine audio prosody measurement, Whisper ASR (when available), and claim verification."""

    def __init__(self):
        self._whisper_model = None
        self._whisper_checked = False
        self._whisper_error: Optional[str] = None

    def _get_whisper_model(self):
        if self._whisper_checked:
            return self._whisper_model
        self._whisper_checked = True
        import os
        if os.getenv("ENABLE_ML_MODELS", "true").strip().lower() in ("0", "false", "no", "off"):
            self._whisper_model = None
            self._whisper_error = "Whisper ASR skipped because ENABLE_ML_MODELS=false."
            return None
        try:
            import whisper
            self._whisper_model = whisper.load_model("base")
            self._whisper_error = None
        except Exception as exc:
            self._whisper_model = None
            self._whisper_error = f"Whisper ASR unavailable in current runtime ({type(exc).__name__})"
            logger.warning("Whisper init failed: %s", exc)
        return self._whisper_model

    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "librosa_acoustic_analysis": True,
            "whisper_asr": {
                "checked": self._whisper_checked,
                "available": self._whisper_model is not None,
                "error": self._whisper_error,
            },
            "indic_whisper_configured": False,
            "audio_deepfake_detector": False,
            "note": "Acoustic measurements reflect physical signal energy/pitch only and are NOT a voice-cloning or deepfake detector.",
        }

    def _transcribe(self, audio_path: Path, language_hint: str = "auto") -> Dict[str, Any]:
        model = self._get_whisper_model()
        if model is None:
            return {
                "status": "unavailable",
                "engine": None,
                "language": None,
                "full_text": "",
                "segments": [],
                "reason": (
                    self._whisper_error
                    or "Whisper speech-to-text runtime is unavailable on this host. "
                       "You may provide a transcript excerpt to verify spoken claims."
                ),
            }
        try:
            import librosa
            import numpy as np

            # Load 16kHz mono float32 directly via librosa so Whisper does not require system `ffmpeg` on PATH.
            try:
                audio_arr, _ = librosa.load(str(audio_path), sr=16000, mono=True)
                audio_input: Any = np.asarray(audio_arr, dtype=np.float32)
            except Exception:
                audio_input = str(audio_path)

            kwargs: Dict[str, Any] = {"fp16": False}
            if language_hint in ("en", "kn"):
                kwargs["language"] = language_hint
            res = model.transcribe(audio_input, **kwargs)
            segments = [
                {
                    "start_sec": round(float(seg.get("start", 0.0)), 2),
                    "end_sec": round(float(seg.get("end", 0.0)), 2),
                    "text": multilingual_service.normalize_text(seg.get("text", "")),
                }
                for seg in (res.get("segments") or [])
                if seg.get("text", "").strip()
            ]
            full_text = multilingual_service.normalize_text(res.get("text", ""))
            det_script = multilingual_service.detect_language(full_text) if full_text else {"code": "unknown"}
            lang_warning = None
            status_val = "ok"
            if language_hint == "kn":
                if not full_text or det_script["code"] == "en":
                    status_val = "kannada_asr_degraded"
                    lang_warning = (
                        "Dedicated IndicWhisper Kannada weights are not installed locally, and general Whisper-base "
                        "did not produce Kannada script output. TruthLens will NOT silently treat English output "
                        "as verified Kannada transcription; please provide or verify the Kannada transcript."
                    )
                else:
                    lang_warning = (
                        "Transcribed using general multilingual openai-whisper-base because dedicated IndicWhisper "
                        "Kannada weights are not installed locally; verify Kannada proper nouns and figures."
                    )
            return {
                "status": status_val,
                "engine": "openai-whisper-base",
                "indic_whisper_available": False,
                "language": res.get("language", "unknown"),
                "detected_transcript_script": det_script["code"],
                "language_warning": lang_warning,
                "full_text": full_text,
                "segments": segments,
            }
        except Exception as exc:
            logger.warning("Whisper transcription failed: %s", exc)
            return {
                "status": "error",
                "engine": "openai-whisper-base",
                "language": None,
                "full_text": "",
                "segments": [],
                "reason": f"Audio transcription failed ({type(exc).__name__}). Check audio quality or format.",
            }

    def analyze_audio(
        self,
        audio_path: Path,
        file_meta: Dict[str, Any],
        user_transcript: Optional[str] = None,
        language_hint: str = "auto",
    ) -> Dict[str, Any]:
        prosody = affective_service.analyze_audio_prosody(audio_path)
        quality_warnings: List[str] = []
        if prosody.get("available"):
            if prosody.get("mean_rms_energy", 1.0) < 0.005:
                quality_warnings.append("Audio signal energy is very low; speech recognition accuracy may be degraded.")
            if prosody.get("duration_seconds", 0.0) < 1.0:
                quality_warnings.append("Audio clip is shorter than 1 second; may not contain complete claims.")

        transcription = self._transcribe(audio_path, language_hint=language_hint)
        text_to_verify = transcription.get("full_text") or (user_transcript or "").strip()

        verification: Optional[Dict[str, Any]] = None
        if text_to_verify:
            verification = verification_service.verify_text(
                input_text=text_to_verify,
                language_hint=language_hint,
                input_type="audio",
                title=f"Audio Verification: {file_meta.get('original_filename', 'upload')}",
                metadata={
                    "file": file_meta,
                    "acoustic_prosody": prosody,
                    "transcription_status": transcription["status"],
                },
            )

        return {
            "modality": "audio",
            "file_metadata": file_meta,
            "acoustic_prosody": prosody,
            "quality_warnings": quality_warnings,
            "transcription": transcription,
            "user_transcript_used": bool(not transcription.get("full_text") and user_transcript),
            "verification": verification,
            "authenticity_disclaimer": (
                "TruthLens measures physical acoustic properties and verifies spoken factual claims. "
                "It does NOT fabricate voice-clone, vocoder, or deepfake detection scores."
            ),
        }


audio_analysis_service = AudioAnalysisService()
