"""
TruthLens 2.2 Unified "Start Investigation" Orchestrator (Part B)
-----------------------------------------------------------------
Single authoritative workflow for ALL 6 supported input types:
  1. text       -> claim extraction + hybrid evidence retrieval + verification + optional text emotion
  2. url        -> SSRF-safe full article extraction + claim verification + text emotion
  3. news_item  -> stored live RSS item + optional full-article extraction + claim verification + text emotion
  4. image      -> EasyOCR (EN+KN) + signal forensic screening (YuNet+ELA+noise+EXIF) + contextual claim verification
  5. audio      -> Whisper ASR + synchronized vocal/text emotion timeline + claim verification
  6. video      -> OpenCV keyframe OCR + FFmpeg audio extraction + Whisper ASR + video temporal forensics + emotion + verification

Strictly executes ONLY modules relevant to the input type and explicitly reports:
  - `modules_plan.executed`
  - `modules_plan.skipped_irrelevant`
  - `modules_plan.unsupported_or_pending`
"""

from __future__ import annotations

import logging
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .audio_analysis_service import audio_analysis_service
from .deepfake_service import deepfake_service
from .emotion_service import emotion_service
from .evidence_retrieval_service import evidence_retrieval_service
from .history_service import history_service
from .image_analysis_service import image_analysis_service
from .live_news_service import live_news_service
from .multilingual_service import multilingual_service
from .verification_service import verification_service
from .video_analysis_service import video_analysis_service

logger = logging.getLogger("truthlens.unified")


class UnifiedInvestigationService:
    """Orchestrates input-aware multimodal investigations and persists complete unified snapshots."""

    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "supported_input_types": ["text", "url", "news_item", "image", "audio", "video"],
            "languages": ["auto", "en", "kn"],
            "routing_matrix": {
                "text": {
                    "runs": ["claim_extraction", "evidence_retrieval", "claim_verification", "conflict_graph", "text_emotion (optional)"],
                    "skips": ["image_ocr", "image_forensic_screening", "whisper_asr", "video_temporal_forensics"],
                },
                "url": {
                    "runs": ["ssrf_safe_article_extraction", "claim_extraction", "evidence_retrieval", "claim_verification", "conflict_graph", "text_emotion"],
                    "skips": ["image_ocr", "image_forensic_screening", "whisper_asr", "video_temporal_forensics"],
                },
                "news_item": {
                    "runs": ["rss_context_lookup", "full_article_extraction_attempt", "claim_extraction", "evidence_retrieval", "claim_verification", "text_emotion"],
                    "skips": ["image_forensic_screening", "whisper_asr", "video_temporal_forensics"],
                },
                "image": {
                    "runs": ["image_ocr_en_kn", "image_forensic_screening_yunet_ela", "contextual_claim_verification"],
                    "skips": ["whisper_asr", "audio_vocal_emotion", "video_temporal_forensics"],
                },
                "audio": {
                    "runs": ["librosa_acoustic_prosody", "whisper_asr", "synchronized_audio_text_emotion", "claim_verification"],
                    "skips": ["image_ocr", "image_forensic_screening", "video_temporal_forensics"],
                },
                "video": {
                    "runs": ["opencv_keyframe_ocr", "ffmpeg_audio_extraction", "whisper_asr", "video_temporal_forensics", "video_emotion_landmarks_and_audio", "claim_verification"],
                    "skips": ["static_url_extraction"],
                },
            },
            "forensic_screening_status": deepfake_service.get_capabilities(),
            "audio_video_status": video_analysis_service.get_capabilities(),
        }

    def _empty_fallback_investigation(
        self,
        input_type: str,
        title: str,
        original_input: str,
        language_hint: str,
        reason: str,
        source_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        now_iso = datetime.now(timezone.utc).isoformat()
        inv_id = f"INV-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
        lang_code = language_hint if language_hint in ("en", "kn") else "unknown"
        return {
            "investigation_id": inv_id,
            "created_at": now_iso,
            "input_type": input_type,
            "title": title,
            "original_input": original_input,
            "source_url": source_url,
            "detected_language": {"code": lang_code, "name": "Kannada" if lang_code == "kn" else "English" if lang_code == "en" else "Undetermined"},
            "requested_language": language_hint,
            "overall_verdict": "INSUFFICIENT_EVIDENCE",
            "overall_verdict_kn": "ಸಾಕಷ್ಟು ಸಾಕ್ಷ್ಯ ಲಭ್ಯವಿಲ್ಲ (Insufficient Evidence)",
            "reasoning_summary": reason,
            "reasoning_summary_kn": "ಈ ಮಾಧ್ಯಮದಿಂದ ಪರಿಶೀಲಿಸಬಹುದಾದ ಪಠ್ಯ ಹೇಳಿಕೆಗಳು ಲಭ್ಯವಾಗದ ಕಾರಣ ತೀರ್ಮಾನ ನೀಡಲಾಗಿಲ್ಲ.",
            "uncertainty": {
                "level": "high_uncertainty_abstained",
                "explanation": reason,
                "calibrated_probability_available": False,
                "note": "TruthLens does not fabricate claims, transcripts, or truth probabilities.",
            },
            "limitations": [reason],
            "claims": [],
            "supporting_sources": [],
            "contradicting_sources": [],
            "context_sources": [],
            "conflict_graph": {"investigation_id": inv_id, "has_meaningful_graph": False, "summary": {"total_nodes": 0, "total_edges": 0}, "nodes": [], "edges": []},
            "provenance": {
                "retrieval_timestamp": now_iso,
                "retrieval_methods": [],
                "external_search_status": "not_queried_no_extractable_claim",
                "corpus_size": len(evidence_retrieval_service.corpus),
                "ml_models_status": {},
                "engine_version": "truthlens-unified-2.2.0",
            },
        }

    def run_text_or_url_or_news(
        self,
        input_type: str,
        text: Optional[str] = None,
        url: Optional[str] = None,
        news_item_id: Optional[str] = None,
        language: str = "auto",
        include_emotion: bool = True,
        title: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        executed: List[Dict[str, Any]] = []
        skipped = ["image_ocr", "image_forensic_screening", "whisper_asr", "audio_vocal_emotion", "video_temporal_forensics"]
        unsupported_or_pending: List[str] = []
        extracted_content: Dict[str, Any] = {}
        article_metadata: Optional[Dict[str, Any]] = None
        source_url = url
        claim_body = (text or "").strip()
        inv_title = (title or "").strip()

        if input_type == "url":
            if not url or not url.strip():
                raise ValueError("A valid public HTTP(S) URL is required for URL investigation.")
            art = evidence_retrieval_service.fetch_external_article(url.strip())
            executed.append({"module": "ssrf_safe_article_extraction", "status": "ok" if art.get("available") else "unavailable", "detail": art.get("reason") or f"{art.get('paragraph_count', 0)} paragraphs extracted"})
            if not art.get("available"):
                raise ValueError(art.get("reason") or "Could not retrieve external article.")
            article_metadata = {
                "url": art.get("url"),
                "canonical_url": art.get("canonical_url"),
                "publisher": art.get("publisher"),
                "author": art.get("author"),
                "published_at": art.get("published_at"),
                "title": art.get("title"),
                "paragraph_count": art.get("paragraph_count"),
            }
            claim_body = f"{art.get('title') or ''}. {art.get('extracted_text') or ''}".strip()
            inv_title = inv_title or (art.get("title") or url.strip())[:140]
            source_url = art.get("canonical_url") or art.get("url")
            extracted_content = {"article_text_excerpt": claim_body[:1200], "paragraph_count": art.get("paragraph_count", 0)}

        elif input_type == "news_item":
            if not news_item_id:
                raise ValueError("news_item_id is required for live news investigation.")
            news_item = live_news_service.get_news_item(news_item_id)
            if not news_item:
                raise LookupError(f"Live news item '{news_item_id}' not found.")
            source_url = news_item.get("source_url")
            inv_title = inv_title or news_item.get("title", "Live News Investigation")
            claim_body = f"{news_item.get('title', '')}. {news_item.get('summary', '')}".strip()
            executed.append({"module": "rss_context_lookup", "status": "ok", "detail": f"{news_item.get('publisher')} ({news_item.get('freshness_label')})"})

            # Attempt SSRF-safe full-article extraction (honest fallback to RSS summary if blocked/paywalled)
            if source_url:
                art = evidence_retrieval_service.fetch_external_article(source_url)
                if art.get("available") and len(art.get("extracted_text") or "") > len(news_item.get("summary") or ""):
                    executed.append({"module": "full_article_extraction", "status": "ok", "detail": f"Extracted {art.get('paragraph_count', 0)} paragraphs from publisher"})
                    claim_body = f"{news_item.get('title', '')}. {art['extracted_text']}".strip()
                    article_metadata = {
                        "url": source_url,
                        "publisher": news_item.get("publisher"),
                        "author": art.get("author"),
                        "published_at": art.get("published_at") or news_item.get("published_at"),
                        "retrieved_at": news_item.get("retrieved_at"),
                        "freshness_label": news_item.get("freshness_label"),
                        "thumbnail_url": news_item.get("thumbnail_url"),
                        "extraction_mode": "full_article",
                    }
                else:
                    executed.append({"module": "full_article_extraction", "status": "fallback_rss_summary", "detail": art.get("reason") or "Used RSS summary"})
                    article_metadata = {
                        "url": source_url,
                        "publisher": news_item.get("publisher"),
                        "published_at": news_item.get("published_at"),
                        "retrieved_at": news_item.get("retrieved_at"),
                        "freshness_label": news_item.get("freshness_label"),
                        "thumbnail_url": news_item.get("thumbnail_url"),
                        "extraction_mode": "rss_summary_only",
                    }
            extracted_content = {"article_text_excerpt": claim_body[:1200]}

        else:
            if not claim_body or len(claim_body) < 5:
                raise ValueError("Please provide at least 5 characters of text to investigate.")
            inv_title = inv_title or claim_body[:120]
            extracted_content = {"submitted_text": claim_body[:1200]}

        # 1. Core Claim Verification
        verification = verification_service.verify_text(
            input_text=claim_body,
            language_hint=language,
            input_type=input_type,
            source_url=source_url,
            title=inv_title,
        )
        executed.append({"module": "claim_extraction_and_verification", "status": "ok", "detail": f"Verdict: {verification['overall_verdict']} ({len(verification.get('claims', []))} statement(s))"})

        # 2. Optional Textual Emotion Analysis (explicitly decoupled from factual verification)
        emotion_result = None
        if include_emotion:
            emotion_result = emotion_service.run_multimodal_emotion_analysis(
                text=claim_body,
                title=f"Unified Emotion: {inv_title[:80]}",
                user_id=user_id,
            )
            executed.append({"module": "textual_emotion_analysis", "status": "ok", "detail": f"Dominant tone: {emotion_result['combined_tone']['dominant_emotion']}"})
        else:
            skipped.append("textual_emotion_analysis")

        verification["unified_sections"] = {
            "input_type": input_type,
            "modules_plan": {
                "executed": executed,
                "skipped_irrelevant": skipped,
                "unsupported_or_pending": unsupported_or_pending,
            },
            "extracted_content": extracted_content,
            "article_metadata": article_metadata,
            "emotion_analysis": emotion_result,
            "forensic_screening": None,
        }
        saved = history_service.save_investigation(verification, user_id=user_id)

        # Link back to live_news_items if investigating a feed item
        if input_type == "news_item" and news_item_id:
            with live_news_service.db.connection() as conn:
                conn.execute(
                    "UPDATE live_news_items SET verification_status = ?, investigation_id = ? WHERE id = ?",
                    (saved["overall_verdict"], saved["investigation_id"], news_item_id),
                )

        return saved

    def run_media_investigation(
        self,
        modality: str,
        file_path: Path,
        file_meta: Dict[str, Any],
        language: str = "auto",
        caption_or_transcript: Optional[str] = None,
        include_forensics: bool = True,
        include_emotion: bool = True,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        executed: List[Dict[str, Any]] = []
        skipped: List[str] = ["static_url_extraction"]
        unsupported_or_pending: List[str] = []
        extracted_content: Dict[str, Any] = {}
        forensic_result: Optional[Dict[str, Any]] = None
        emotion_result: Optional[Dict[str, Any]] = None
        verification: Optional[Dict[str, Any]] = None

        filename = file_meta.get("original_filename", f"uploaded_{modality}")

        if modality == "image":
            skipped.extend(["whisper_asr", "audio_vocal_emotion", "video_temporal_forensics"])
            img_res = image_analysis_service.analyze_image(
                file_path, file_meta, user_caption=caption_or_transcript, language_hint=language
            )
            executed.append({"module": "image_ocr_en_kn", "status": img_res["ocr"]["status"], "detail": f"{len(img_res['ocr'].get('blocks', []))} text block(s)"})
            extracted_content = {
                "ocr_text": img_res["ocr"].get("extracted_text", ""),
                "ocr_status": img_res["ocr"]["status"],
                "ocr_engine": img_res["ocr"].get("engine"),
                "ocr_blocks_count": len(img_res["ocr"].get("blocks", [])),
                "exif_present": img_res.get("exif_present", False),
                "visual_metrics": img_res.get("visual_metrics"),
                "user_caption": caption_or_transcript,
            }
            verification = img_res.get("verification")

            if include_forensics:
                forensic_result = deepfake_service.analyze_image(file_path, file_meta, user_id=user_id)
                executed.append({"module": "image_forensic_screening", "status": "ok", "detail": forensic_result["verdict"]})
                if not forensic_result["model_info"]["neural_deepfake_classifier_available"]:
                    unsupported_or_pending.append("neural_face_manipulation_classifier (pending trained FaceForensics++/DFDC ONNX checkpoint)")
            else:
                skipped.append("image_forensic_screening")

            text_for_emo = (img_res["ocr"].get("extracted_text") or caption_or_transcript or "").strip()
            if include_emotion and text_for_emo:
                emotion_result = emotion_service.run_multimodal_emotion_analysis(
                    text=text_for_emo, title=f"Image Text Emotion: {filename}", user_id=user_id
                )
                executed.append({"module": "textual_emotion_analysis", "status": "ok", "detail": emotion_result["combined_tone"]["dominant_emotion"]})

            if verification is None:
                verification = self._empty_fallback_investigation(
                    "image",
                    f"Image Investigation: {filename}",
                    caption_or_transcript or f"[Image file: {filename}]",
                    language,
                    "No checkable text could be extracted via OCR and no user caption was provided. Forensic screening results are attached below.",
                )

        elif modality == "audio":
            skipped.extend(["image_ocr", "image_forensic_screening", "video_temporal_forensics"])
            aud_res = audio_analysis_service.analyze_audio(
                file_path, file_meta, user_transcript=caption_or_transcript, language_hint=language
            )
            trans = aud_res["transcription"]
            executed.append({"module": "whisper_asr", "status": trans["status"], "detail": trans.get("engine") or trans.get("reason")})
            executed.append({"module": "librosa_acoustic_prosody", "status": "ok" if aud_res["acoustic_prosody"].get("available") else "unavailable", "detail": f"Duration: {aud_res['acoustic_prosody'].get('duration_seconds', 0)}s"})
            if language == "kn":
                unsupported_or_pending.append("indic_whisper_kannada_asr (using OpenAI Whisper base; dedicated IndicWhisper checkpoint not installed)")
            unsupported_or_pending.append("audio_voice_clone_deepfake_detector (not implemented; physical prosody only)")

            full_transcript = (trans.get("full_text") or caption_or_transcript or "").strip()
            extracted_content = {
                "transcription_status": trans["status"],
                "transcription_engine": trans.get("engine"),
                "detected_speech_language": trans.get("language"),
                "transcript_text": full_transcript,
                "transcript_segments": trans.get("segments", []),
                "quality_warnings": aud_res.get("quality_warnings", []),
                "acoustic_prosody": aud_res.get("acoustic_prosody"),
            }
            verification = aud_res.get("verification")

            if include_emotion:
                emotion_result = emotion_service.run_multimodal_emotion_analysis(
                    text=full_transcript or None,
                    audio_path=file_path,
                    title=f"Audio Emotion: {filename}",
                    user_id=user_id,
                    transcript_segments=trans.get("segments") or [],
                )
                executed.append({"module": "synchronized_audio_text_emotion", "status": "ok", "detail": emotion_result["combined_tone"]["dominant_emotion"]})

            if verification is None:
                verification = self._empty_fallback_investigation(
                    "audio",
                    f"Audio Investigation: {filename}",
                    full_transcript or f"[Audio file: {filename}]",
                    language,
                    trans.get("reason") or "No verifiable spoken claims were extracted from this audio file.",
                )

        elif modality == "video":
            vid_res = video_analysis_service.analyze_video(
                file_path,
                file_meta,
                max_sampled_frames=6,
                user_transcript=caption_or_transcript,
                language_hint=language,
            )
            executed.append({"module": "opencv_keyframe_ocr", "status": vid_res["keyframe_sampling"]["ocr_status"], "detail": f"{vid_res['keyframe_sampling']['frames_inspected']} frames inspected"})
            executed.append({"module": "ffmpeg_audio_extraction", "status": vid_res["audio_extraction"]["status"], "detail": vid_res["audio_extraction"].get("reason") or "16 kHz mono WAV extracted"})

            aud_sub = vid_res.get("audio_analysis") or {}
            trans_sub = aud_sub.get("transcription") or {}
            if trans_sub:
                executed.append({"module": "whisper_asr", "status": trans_sub.get("status", "unavailable"), "detail": trans_sub.get("engine") or trans_sub.get("reason")})

            extracted_content = {
                "video_metrics": vid_res.get("video_metrics"),
                "visible_text": vid_res.get("visible_text", ""),
                "spoken_text": vid_res.get("spoken_text", ""),
                "spoken_vs_visual_comparison": vid_res.get("spoken_vs_visual_comparison"),
                "sampled_frames": vid_res["keyframe_sampling"].get("frames", []),
                "audio_extraction": vid_res.get("audio_extraction"),
            }
            verification = vid_res.get("verification")

            if include_forensics:
                forensic_result = deepfake_service.analyze_video(file_path, file_meta, max_frames=8, user_id=user_id)
                executed.append({"module": "video_temporal_forensics", "status": "ok", "detail": forensic_result["verdict"]})
                if not forensic_result["model_info"]["neural_deepfake_classifier_available"]:
                    unsupported_or_pending.append("neural_video_deepfake_classifier (pending trained FaceForensics++/DFDC ONNX checkpoint)")

            if include_emotion:
                # Extract temp WAV for vocal emotion if audio exists
                combined_txt = ". ".join([p for p in (vid_res.get("visible_text"), vid_res.get("spoken_text")) if p])
                with tempfile.TemporaryDirectory(prefix="tl_uvid_emo_") as tmpdir:
                    wav_tmp = Path(tmpdir) / "audio.wav"
                    ext_chk = video_analysis_service._extract_audio_ffmpeg(file_path, wav_tmp)
                    emotion_result = emotion_service.run_multimodal_emotion_analysis(
                        text=combined_txt or None,
                        audio_path=wav_tmp if ext_chk.get("status") == "ok" else None,
                        video_path=file_path,
                        title=f"Video Emotion: {filename}",
                        user_id=user_id,
                        transcript_segments=trans_sub.get("segments") or [],
                    )
                executed.append({"module": "video_emotion_analysis", "status": "ok", "detail": emotion_result["combined_tone"]["dominant_emotion"]})
                unsupported_or_pending.append("neural_facial_expression_recognition (landmark geometry only; never infers psychological feelings)")

            if verification is None:
                verification = self._empty_fallback_investigation(
                    "video",
                    f"Video Investigation: {filename}",
                    caption_or_transcript or f"[Video file: {filename}]",
                    language,
                    "No checkable text or spoken claims were extracted from this video. Forensic and emotion signals are attached below.",
                )
        else:
            raise ValueError(f"Unsupported media modality '{modality}'.")

        verification["unified_sections"] = {
            "input_type": modality,
            "file_metadata": file_meta,
            "modules_plan": {
                "executed": executed,
                "skipped_irrelevant": skipped,
                "unsupported_or_pending": unsupported_or_pending,
            },
            "extracted_content": extracted_content,
            "article_metadata": None,
            "emotion_analysis": emotion_result,
            "forensic_screening": forensic_result,
        }
        saved = history_service.save_investigation(verification, user_id=user_id)
        history_service.save_uploaded_media(
            modality, file_meta, {"unified": True}, investigation_id=saved["investigation_id"], user_id=user_id
        )
        return saved


unified_investigation_service = UnifiedInvestigationService()
