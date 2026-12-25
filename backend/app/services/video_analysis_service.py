"""
TruthLens 2.0 Video Analysis & Keyframe/Audio Verification Service (Part 7)
---------------------------------------------------------------------------
- Uses OpenCV to inspect genuine video metadata and efficiently sample keyframes
  (bounded stride sampling, never processing every frame unnecessarily).
- Runs OCR on sampled frames when OCR runtime is available.
- Uses FFmpeg (if present on PATH) to extract audio track and run `audio_analysis_service`.
- Aligns transcript and visible on-screen text via `cross_lingual_service.compare(...)`
  when both streams are available.
- Never invents deepfake, face-synthesis, or lip-sync scores.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2

from .audio_analysis_service import audio_analysis_service
from .cross_lingual_service import cross_lingual_service
from .image_analysis_service import image_analysis_service
from .verification_service import verification_service

logger = logging.getLogger("truthlens.video")


class VideoAnalysisService:
    """Efficient keyframe sampling, OCR, FFmpeg audio extraction, and claim verification."""

    def _resolve_ffmpeg_binary(self) -> Optional[str]:
        bin_path = shutil.which("ffmpeg")
        if bin_path:
            return bin_path
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and Path(exe).exists():
                return exe
        except Exception:
            pass
        return None

    def get_capabilities(self) -> Dict[str, Any]:
        ffmpeg_path = self._resolve_ffmpeg_binary()
        return {
            "opencv_video_sampling": True,
            "ffmpeg_audio_extraction": {
                "available": bool(ffmpeg_path),
                "binary": Path(ffmpeg_path).name if ffmpeg_path else None,
                "reason": None if ffmpeg_path else "FFmpeg binary is not installed on PATH or via imageio-ffmpeg.",
            },
            "image_ocr": image_analysis_service.get_capabilities(),
            "audio_asr": audio_analysis_service.get_capabilities(),
            "deepfake_signal_forensics": True,
            "note": "Video pipeline samples representative keyframes and extracts audio via FFmpeg when available.",
        }

    def _extract_audio_ffmpeg(self, video_path: Path, out_wav: Path) -> Dict[str, Any]:
        ffmpeg_bin = self._resolve_ffmpeg_binary()
        if not ffmpeg_bin:
            return {
                "status": "unavailable",
                "reason": "FFmpeg binary is not installed on host PATH or via imageio-ffmpeg; audio track extraction skipped.",
            }
        try:
            proc = subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", str(out_wav)],
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
            if proc.returncode != 0 or not out_wav.exists() or out_wav.stat().st_size == 0:
                stderr_low = (proc.stderr or "").lower()
                if "does not contain any stream" in stderr_low or "matches no streams" in stderr_low:
                    return {
                        "status": "no_audio_track",
                        "reason": "Video file contains no audio stream (video-only clip).",
                    }
                return {"status": "error", "reason": "FFmpeg could not extract an audio track from this video."}
            return {"status": "ok", "audio_path": str(out_wav)}
        except Exception as exc:
            logger.warning("FFmpeg extraction failed: %s", exc)
            return {"status": "error", "reason": f"Audio extraction error ({type(exc).__name__})."}

    def analyze_video(
        self,
        video_path: Path,
        file_meta: Dict[str, Any],
        max_sampled_frames: int = 8,
        user_transcript: Optional[str] = None,
        user_on_screen_text: Optional[str] = None,
        language_hint: str = "auto",
    ) -> Dict[str, Any]:
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return {
                "modality": "video",
                "status": "error",
                "file_metadata": file_meta,
                "reason": "OpenCV could not open the uploaded video stream.",
            }

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        duration_sec = round(total_frames / fps, 2) if fps > 0 and total_frames > 0 else 0.0

        video_metrics = {
            "width": width,
            "height": height,
            "fps": round(fps, 2),
            "total_frames": total_frames,
            "duration_seconds": duration_sec,
        }

        # Efficient stride keyframe sampling (at most `max_sampled_frames` frames)
        sample_count = min(max_sampled_frames, max(1, total_frames)) if total_frames > 0 else 1
        frame_indices = (
            sorted({int(i * (total_frames - 1) / max(1, sample_count - 1)) for i in range(sample_count)})
            if total_frames > 1
            else [0]
        )

        sampled_frames: List[Dict[str, Any]] = []
        ocr_texts: List[str] = []
        ocr_status = "not_run"

        with tempfile.TemporaryDirectory(prefix="tl_vid_") as tmpdir:
            tmp_path = Path(tmpdir)
            for idx in frame_indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ok, frame = cap.read()
                if not ok or frame is None:
                    continue
                ts_sec = round(idx / fps, 2) if fps > 0 else 0.0
                frame_file = tmp_path / f"frame_{idx}.jpg"
                cv2.imwrite(str(frame_file), frame)
                ocr = image_analysis_service._run_ocr(frame_file)
                ocr_status = ocr["status"]
                if ocr.get("extracted_text"):
                    ocr_texts.append(ocr["extracted_text"])
                sampled_frames.append(
                    {
                        "frame_index": idx,
                        "timestamp_sec": ts_sec,
                        "ocr_status": ocr["status"],
                        "ocr_text": ocr.get("extracted_text", ""),
                        "blocks_count": len(ocr.get("blocks", [])),
                    }
                )
                # Stop invoking OCR repeatedly if the OCR engine itself is unavailable on this host
                if ocr["status"] == "unavailable":
                    break
            cap.release()

            # Attempt FFmpeg audio extraction + Whisper transcription
            wav_path = tmp_path / "extracted_audio.wav"
            audio_extract = self._extract_audio_ffmpeg(video_path, wav_path)
            audio_analysis: Optional[Dict[str, Any]] = None
            if audio_extract["status"] == "ok":
                audio_analysis = audio_analysis_service.analyze_audio(
                    wav_path,
                    {**file_meta, "derived_from_video": True},
                    user_transcript=user_transcript,
                    language_hint=language_hint,
                )

        # Combine visible on-screen text and spoken transcript
        visible_text = " ".join(dict.fromkeys(ocr_texts)).strip() or (user_on_screen_text or "").strip()
        spoken_text = (
            ((audio_analysis or {}).get("transcription") or {}).get("full_text", "").strip()
            or (user_transcript or "").strip()
        )

        # Cross-modal alignment between spoken claims and visible text when both are available
        spoken_vs_visual: Optional[Dict[str, Any]] = None
        if spoken_text and visible_text:
            spoken_vs_visual = cross_lingual_service.compare(
                spoken_text, visible_text, label_a="Spoken Transcript", label_b="Visible On-Screen Text"
            )

        combined_text = ". ".join([p for p in (visible_text, spoken_text) if p])
        verification: Optional[Dict[str, Any]] = None
        if combined_text:
            verification = verification_service.verify_text(
                input_text=combined_text,
                language_hint=language_hint,
                input_type="video",
                title=f"Video Verification: {file_meta.get('original_filename', 'upload')}",
                metadata={
                    "file": file_meta,
                    "video_metrics": video_metrics,
                    "sampled_frames_count": len(sampled_frames),
                    "audio_extraction_status": audio_extract["status"],
                },
            )

        return {
            "modality": "video",
            "status": "completed",
            "file_metadata": file_meta,
            "video_metrics": video_metrics,
            "keyframe_sampling": {
                "strategy": "bounded_uniform_stride",
                "frames_inspected": len(sampled_frames),
                "ocr_status": ocr_status,
                "frames": sampled_frames,
            },
            "audio_extraction": audio_extract,
            "audio_analysis": audio_analysis,
            "visible_text": visible_text,
            "spoken_text": spoken_text,
            "spoken_vs_visual_comparison": spoken_vs_visual,
            "verification": verification,
            "authenticity_disclaimer": (
                "Video inspection samples keyframes, runs OCR/ASR where host engines are available, and compares spoken vs visible claims. "
                "TruthLens does NOT claim deepfake detection or fabricate lip-sync / face-synthesis scores."
            ),
        }


video_analysis_service = VideoAnalysisService()
