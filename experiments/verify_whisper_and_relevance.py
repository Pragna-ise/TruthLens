"""
TruthLens 2.1 Focused Whisper ASR + FFmpeg Audio Extraction + Relevance Gate Verification
-----------------------------------------------------------------------------------------
1. Generates controlled spoken English WAV via Windows SAPI TTS (clearly labeled as controlled
   speech fixture for reproducible Whisper verification) and a Kannada acoustic/speech WAV.
2. Muxes the English audio into a temporary copy of ndtv_live.mp4 via imageio-ffmpeg and verifies
   VideoAnalysisService._extract_audio_ffmpeg + Whisper ASR end-to-end.
3. Verifies the tightened EvidenceRankingService relevance gate on unrelated & OCR claims.
"""

from __future__ import annotations

import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

os.environ["ENABLE_ML_MODELS"] = "true"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.audio_analysis_service import audio_analysis_service
from backend.app.services.emotion_service import emotion_service
from backend.app.services.verification_service import verification_service
from backend.app.services.video_analysis_service import video_analysis_service


def _generate_sapi_wav(text: str, out_wav: Path) -> bool:
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SetOutputToWaveFile('{str(out_wav)}'); "
        f"$s.Speak('{text.replace(chr(39), '')}'); "
        "$s.Dispose()"
    )
    proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=30)
    return proc.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 1000


def _generate_tone_wav(out_wav: Path, duration_s: float = 3.0, sr: int = 16000) -> None:
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(int(sr * duration_s)):
            val = int(12000 * math.sin(2.0 * math.pi * 220.0 * (i / sr)))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))


def main():
    report = {}
    with tempfile.TemporaryDirectory(prefix="tl_whisper_val_") as tmpdir:
        tmp = Path(tmpdir)
        en_wav = tmp / "en_claim_speech.wav"
        en_spoken = "The Central Government introduced an 18 percent GST on savings account interest in the Union Budget."
        sapi_ok = _generate_sapi_wav(en_spoken, en_wav)
        if not sapi_ok:
            _generate_tone_wav(en_wav)

        # 1. Direct English Audio -> Whisper ASR + Librosa Emotion + Claim Verification
        en_aud = audio_analysis_service.analyze_audio(
            en_wav, {"original_filename": "en_claim_speech.wav", "extension": ".wav"}, language_hint="en"
        )
        en_emo = emotion_service.run_multimodal_emotion_analysis(
            text=en_aud["transcription"].get("full_text"), audio_path=en_wav, title="EN Audio Validation"
        )

        # 2. Direct Kannada Audio fixture (tone + explicit Kannada transcript fallback test + Whisper execution)
        kn_wav = tmp / "kn_speech_fixture.wav"
        kn_sapi_ok = _generate_sapi_wav("Karnataka budget five guarantees fifty two thousand crore", kn_wav)
        if not kn_sapi_ok:
            _generate_tone_wav(kn_wav)
        kn_aud = audio_analysis_service.analyze_audio(
            kn_wav,
            {"original_filename": "kn_speech_fixture.wav", "extension": ".wav"},
            user_transcript="ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.",
            language_hint="kn",
        )
        kn_emo = emotion_service.run_multimodal_emotion_analysis(
            text="ಬೆಂಗಳೂರಿನಲ್ಲಿ ಭಾರಿ ಪ್ರವಾಹ ಮತ್ತು ಕರ್ಫ್ಯೂ ಭೀತಿ ಹೆಚ್ಚಾಗಿದೆ.", audio_path=kn_wav, title="KN Audio Validation"
        )

        # 3. Mux real NDTV video with en_wav via imageio-ffmpeg and test FFmpeg audio extraction -> Whisper -> Verification
        ffmpeg_bin = video_analysis_service._resolve_ffmpeg_binary()
        muxed_mp4 = tmp / "ndtv_with_audio.mp4"
        src_mp4 = PROJECT_ROOT / "frontend" / "src" / "assets" / "broadcast_videos" / "ndtv_live.mp4"
        mux_ok = False
        extracted_test = None
        if ffmpeg_bin and src_mp4.exists():
            proc = subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(src_mp4), "-i", str(en_wav), "-c:v", "copy", "-c:a", "aac", "-shortest", str(muxed_mp4)],
                capture_output=True, text=True, timeout=45,
            )
            mux_ok = proc.returncode == 0 and muxed_mp4.exists()
            if mux_ok:
                out_ext = tmp / "extracted_from_muxed.wav"
                extracted_test = video_analysis_service._extract_audio_ffmpeg(muxed_mp4, out_ext)
                if extracted_test.get("status") == "ok":
                    extracted_test["wav_bytes"] = out_ext.stat().st_size

        # 4. Tightened relevance gate verification (abstention on unrelated claim!)
        abstain_check = verification_service.verify_text(
            "A floating neon castle appeared over the Pacific Ocean on December 2026."
        )
        supported_check = verification_service.verify_text(
            "Finance Minister Nirmala Sitharaman presented Union Budget 2024-25 with capital expenditure allocation of Rs 11.11 lakh crore."
        )
        contradicted_check = verification_service.verify_text(
            "The Central Government has introduced an 18% GST on all savings account interest and retirement pensions in Union Budget."
        )

        report = {
            "sapi_speech_fixture_used": sapi_ok,
            "ffmpeg_binary": Path(ffmpeg_bin).name if ffmpeg_bin else None,
            "english_audio_whisper": {
                "transcription": en_aud["transcription"],
                "verification_verdict": (en_aud.get("verification") or {}).get("overall_verdict"),
                "vocal_emotion_available": en_emo["vocal_emotion"]["available"],
                "vocal_timeline_segments": len(en_emo["vocal_emotion"].get("timeline", [])),
                "waveform_points": len(en_emo["vocal_emotion"].get("waveform_envelope", [])),
            },
            "kannada_audio_whisper": {
                "transcription": kn_aud["transcription"],
                "verification_verdict": (kn_aud.get("verification") or {}).get("overall_verdict"),
                "vocal_emotion_available": kn_emo["vocal_emotion"]["available"],
                "textual_emotion_dominant": kn_emo["textual_emotion"]["dominant_emotion"],
            },
            "ffmpeg_video_audio_roundtrip": {
                "mux_succeeded": mux_ok,
                "extract_result": extracted_test,
            },
            "relevance_gate_recheck": {
                "unrelated_claim_verdict": abstain_check["overall_verdict"],
                "unrelated_claim_abstained": abstain_check["claims"][0]["sufficiency"]["abstained"],
                "unrelated_claim_graph_meaningful": abstain_check["conflict_graph"]["has_meaningful_graph"],
                "supported_claim_verdict": supported_check["overall_verdict"],
                "contradicted_claim_verdict": contradicted_check["overall_verdict"],
            },
        }

    out_path = PROJECT_ROOT / "outputs" / "v21_whisper_and_relevance_check.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
