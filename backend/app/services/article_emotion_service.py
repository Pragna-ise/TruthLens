"""
TruthLens 2.8 Per-Article Live News Emotion Intelligence Service
----------------------------------------------------------------
Provides independent, persisted, idempotent Emotion Intelligence for every
article stored in `live_news_items`:

  - Lifecycle states: `pending`, `processing`, `completed`, `failed`,
    `unsupported_language`, `insufficient_text`.
  - Non-blocking background execution (never delays Live News article display!).
  - Idempotent UNIQUE(article_id, modality) records prevent duplicate processing.
  - Separate Headline vs. Article-Body textual emotion analysis across the
    expanded 22-category multi-label taxonomy.
  - Separate Vocal and Visible Facial-Expression modality records when actual
    audio/video media is associated with an article; explicitly marks vocal and
    facial modalities `unavailable` for text-only articles (NEVER inferred from text!).
  - Real-time SSE events (`article_emotion_started`, `article_emotion_completed`,
    `article_emotion_failed`) published via `live_event_bus`.
  - Real database-backed Live News Emotion Overview aggregation.
"""

from __future__ import annotations

import json
import logging
import tempfile
import threading
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from ..db.database import TruthLensDatabase, db
from .audio_analysis_service import audio_analysis_service
from .emotion_service import (
    EMOTION_CATEGORIES,
    MODEL_NAME,
    MODEL_VERSION,
    EmotionService,
    emotion_service,
)
from .live_event_bus import live_event_bus
from .video_analysis_service import video_analysis_service

logger = logging.getLogger("truthlens.article_emotion")

VALID_STATUSES = (
    "pending",
    "processing",
    "completed",
    "failed",
    "unsupported_language",
    "insufficient_text",
)


def _loads_safe(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def _row_to_modality_dict(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "article_id": row["article_id"],
        "modality": row["modality"],
        "language": row["language"],
        "model_name": row["model_name"],
        "model_version": row["model_version"],
        "analysis_status": row["analysis_status"],
        "dominant_emotion": row.get("dominant_emotion"),
        "secondary_emotions": _loads_safe(row.get("secondary_emotions_json"), []),
        "detected_emotions": _loads_safe(row.get("detected_emotions_json"), []),
        "sentiment": row.get("sentiment"),
        "intensity_band": row.get("intensity_band"),
        "subjectivity_label": row.get("subjectivity_label"),
        "headline_emotion": _loads_safe(row.get("headline_emotion_json"), None),
        "body_emotion": _loads_safe(row.get("body_emotion_json"), None),
        "headline_body_comparison": _loads_safe(row.get("headline_body_diff_json"), None),
        "distribution": _loads_safe(row.get("scores_json"), {}),
        "supporting_excerpts": _loads_safe(row.get("supporting_excerpts_json"), []),
        "sentence_progression": _loads_safe(row.get("sentence_progression_json"), None),
        "media_timeline": _loads_safe(row.get("media_timeline_json"), None),
        "limitations": _loads_safe(row.get("limitations_json"), []),
        "error_message": row.get("error_message"),
        "analyzed_at": row.get("analyzed_at"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


class ArticleEmotionService:
    """Idempotent per-article emotion analysis, background queue & real DB overview."""

    def __init__(
        self,
        database: Optional[TruthLensDatabase] = None,
        emo_engine: Optional[EmotionService] = None,
    ):
        self.db = database or db
        self.emotion_engine = emo_engine or (EmotionService(database=self.db) if database else emotion_service)
        self._in_flight: set = set()
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Idempotent Pending Registration (Non-Blocking on Ingest)
    # ------------------------------------------------------------------

    def ensure_pending_record(
        self,
        article_id: str,
        language: str = "unknown",
        modality: str = "textual",
    ) -> Dict[str, Any]:
        """Idempotently create a `pending` record if none exists yet for (article_id, modality)."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            existing = conn.execute(
                "SELECT * FROM article_emotion_analyses WHERE article_id = ? AND modality = ?",
                (article_id, modality),
            ).fetchone()
            if existing:
                return _row_to_modality_dict(dict(existing))

            rec_id = f"AEMO-{uuid.uuid4().hex[:10].upper()}"
            conn.execute(
                """
                INSERT INTO article_emotion_analyses (
                    id, article_id, modality, language, model_name, model_version,
                    analysis_status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (rec_id, article_id, modality, language or "unknown", MODEL_NAME, MODEL_VERSION, now_iso, now_iso),
            )
            created = conn.execute("SELECT * FROM article_emotion_analyses WHERE id = ?", (rec_id,)).fetchone()
            return _row_to_modality_dict(dict(created))

    def queue_article_emotion_async(self, article_id: str, force: bool = False) -> bool:
        """
        Dispatch non-blocking background thread for per-article textual emotion analysis.
        Idempotent: skips if already in-flight for the same article_id.
        """
        with self._lock:
            if article_id in self._in_flight:
                return False
            self._in_flight.add(article_id)

        def _worker() -> None:
            try:
                self.analyze_article_textual(article_id, force=force)
            except Exception as exc:
                logger.warning("Background article emotion failed for %s: %s", article_id, exc)
            finally:
                with self._lock:
                    self._in_flight.discard(article_id)

        t = threading.Thread(target=_worker, name=f"tl-art-emo-{article_id[-6:]}", daemon=True)
        t.start()
        return True

    # ------------------------------------------------------------------
    # Synchronous / Background Textual Analysis Execution
    # ------------------------------------------------------------------

    def analyze_article_textual(
        self,
        article_id: str,
        force: bool = False,
        publish_events: bool = True,
    ) -> Optional[Dict[str, Any]]:
        """
        Analyze an article's headline and body separately and persist into `article_emotion_analyses`.
        Idempotent: if already `completed` and `force=False`, returns the stored record without recomputing.
        """
        with self.db.connection() as conn:
            art_row = conn.execute("SELECT * FROM live_news_items WHERE id = ?", (article_id,)).fetchone()
            if not art_row:
                return None
            art = dict(art_row)
            existing = conn.execute(
                "SELECT * FROM article_emotion_analyses WHERE article_id = ? AND modality = 'textual'",
                (article_id,),
            ).fetchone()
            if existing and not force and existing["analysis_status"] in ("completed", "unsupported_language", "insufficient_text"):
                return _row_to_modality_dict(dict(existing))

            now_iso = datetime.now(timezone.utc).isoformat()
            if existing:
                rec_id = existing["id"]
                conn.execute(
                    """
                    UPDATE article_emotion_analyses
                    SET analysis_status = 'processing', error_message = NULL, updated_at = ?
                    WHERE id = ?
                    """,
                    (now_iso, rec_id),
                )
            else:
                rec_id = f"AEMO-{uuid.uuid4().hex[:10].upper()}"
                conn.execute(
                    """
                    INSERT INTO article_emotion_analyses (
                        id, article_id, modality, language, model_name, model_version,
                        analysis_status, created_at, updated_at
                    ) VALUES (?, ?, 'textual', ?, ?, ?, 'processing', ?, ?)
                    """,
                    (rec_id, article_id, art.get("language") or "unknown", MODEL_NAME, MODEL_VERSION, now_iso, now_iso),
                )

        if publish_events:
            live_event_bus.publish(
                "article_emotion_started",
                {"article_id": article_id, "modality": "textual", "status": "processing"},
            )

        try:
            res = self.emotion_engine.analyze_article_emotion(
                title=art.get("title") or "",
                body=art.get("summary") or "",
                language_hint=art.get("language"),
            )
            done_iso = datetime.now(timezone.utc).isoformat()
            lang_code = (res.get("language") or {}).get("code") or art.get("language") or "unknown"
            status_val = res["analysis_status"]
            with self.db.connection() as conn:
                conn.execute(
                    """
                    UPDATE article_emotion_analyses
                    SET language = ?,
                        model_name = ?,
                        model_version = ?,
                        analysis_status = ?,
                        dominant_emotion = ?,
                        secondary_emotions_json = ?,
                        detected_emotions_json = ?,
                        sentiment = ?,
                        intensity_band = ?,
                        subjectivity_label = ?,
                        headline_emotion_json = ?,
                        body_emotion_json = ?,
                        headline_body_diff_json = ?,
                        scores_json = ?,
                        supporting_excerpts_json = ?,
                        sentence_progression_json = ?,
                        limitations_json = ?,
                        error_message = ?,
                        analyzed_at = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        lang_code,
                        res.get("model_name", MODEL_NAME),
                        res.get("model_version", MODEL_VERSION),
                        status_val,
                        res.get("dominant_emotion"),
                        json.dumps(res.get("secondary_emotions") or [], ensure_ascii=False),
                        json.dumps(res.get("detected_emotions") or [], ensure_ascii=False),
                        res.get("sentiment"),
                        res.get("intensity_band"),
                        res.get("subjectivity_label"),
                        json.dumps(res.get("headline_emotion"), ensure_ascii=False) if res.get("headline_emotion") is not None else None,
                        json.dumps(res.get("body_emotion"), ensure_ascii=False) if res.get("body_emotion") is not None else None,
                        json.dumps(res.get("headline_body_comparison"), ensure_ascii=False) if res.get("headline_body_comparison") is not None else None,
                        json.dumps(res.get("active_distribution") or res.get("distribution") or {}, ensure_ascii=False),
                        json.dumps(res.get("supporting_excerpts") or [], ensure_ascii=False),
                        json.dumps(res.get("sentence_progression"), ensure_ascii=False) if res.get("sentence_progression") is not None else None,
                        json.dumps(res.get("limitations") or [], ensure_ascii=False),
                        res.get("error_message"),
                        res.get("analyzed_at", done_iso),
                        done_iso,
                        rec_id,
                    ),
                )
                row = conn.execute("SELECT * FROM article_emotion_analyses WHERE id = ?", (rec_id,)).fetchone()
                out = _row_to_modality_dict(dict(row))

            if publish_events:
                live_event_bus.publish(
                    "article_emotion_completed",
                    {
                        "article_id": article_id,
                        "modality": "textual",
                        "analysis_status": out["analysis_status"],
                        "dominant_emotion": out["dominant_emotion"],
                        "secondary_emotions": out["secondary_emotions"],
                        "language": out["language"],
                    },
                )
            return out
        except Exception as exc:
            err_msg = f"Emotion model execution error ({type(exc).__name__}): {str(exc)[:220]}"
            fail_iso = datetime.now(timezone.utc).isoformat()
            logger.warning("Article textual emotion failed for %s: %s", article_id, exc)
            with self.db.connection() as conn:
                conn.execute(
                    """
                    UPDATE article_emotion_analyses
                    SET analysis_status = 'failed', error_message = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (err_msg, fail_iso, rec_id),
                )
                row = conn.execute("SELECT * FROM article_emotion_analyses WHERE id = ?", (rec_id,)).fetchone()
                out = _row_to_modality_dict(dict(row))
            if publish_events:
                live_event_bus.publish(
                    "article_emotion_failed",
                    {"article_id": article_id, "modality": "textual", "error": err_msg},
                )
            return out

    # ------------------------------------------------------------------
    # Optional Associated Audio / Video Modality Analysis (Strictly Separate)
    # ------------------------------------------------------------------

    def analyze_article_media(
        self,
        article_id: str,
        audio_path: Optional[Path] = None,
        video_path: Optional[Path] = None,
        language_hint: str = "auto",
    ) -> Dict[str, Any]:
        """
        Associate actual audio or video media with a stored article and run strictly separate
        Vocal (prosody + separate Whisper transcript) and/or Visible Facial-Expression analyses.
        NEVER infers vocal or facial emotion from article text.
        """
        with self.db.connection() as conn:
            art = conn.execute("SELECT id, language FROM live_news_items WHERE id = ?", (article_id,)).fetchone()
            if not art:
                raise ValueError(f"Article '{article_id}' not found.")
            art_lang = art["language"] or language_hint or "auto"

        results: Dict[str, Any] = {}
        effective_audio = audio_path

        with tempfile.TemporaryDirectory(prefix="tl_art_media_emo_") as tmpdir:
            if video_path and video_path.exists():
                # 1. Facial landmark analysis (strictly observable cues only)
                facial_res = self.emotion_engine.analyze_video_facial_expressions(video_path)
                results["facial"] = self._upsert_media_modality_record(
                    article_id=article_id,
                    modality="facial",
                    language=art_lang,
                    model_name=facial_res.get("model_used", "opencv-yunet-landmark-geometry"),
                    model_version="2.8.0",
                    status="completed" if facial_res.get("available") else "failed",
                    dominant_emotion=None,  # Facial landmarks NEVER map onto internal emotion classes
                    scores={},
                    media_timeline=facial_res.get("timeline"),
                    limitations=[facial_res.get("disclaimer") or "Facial geometry never infers internal psychological state."],
                    error_message=facial_res.get("reason"),
                )
                # 2. Extract audio track from video safely via bounded FFmpeg
                if effective_audio is None:
                    wav_path = Path(tmpdir) / "article_video_audio.wav"
                    ext = video_analysis_service._extract_audio_ffmpeg(video_path, wav_path)
                    if ext.get("status") == "ok":
                        effective_audio = wav_path

            if effective_audio and effective_audio.exists():
                vocal_res = self.emotion_engine.analyze_audio_emotion(effective_audio)
                asr = audio_analysis_service._transcribe(effective_audio, language_hint=art_lang)
                timeline_payload = {
                    "duration_seconds": vocal_res.get("duration_seconds"),
                    "waveform_envelope": vocal_res.get("waveform_envelope") or [],
                    "frequency_spectrum": vocal_res.get("frequency_spectrum") or [],
                    "vocal_timeline": vocal_res.get("timeline") or [],
                    "separate_transcription": asr,
                }
                results["vocal"] = self._upsert_media_modality_record(
                    article_id=article_id,
                    modality="vocal",
                    language=asr.get("language") or art_lang,
                    model_name=vocal_res.get("model_used", "librosa-prosodic-segmentation-2.8"),
                    model_version="2.8.0",
                    status="completed" if vocal_res.get("available") else "failed",
                    dominant_emotion=vocal_res.get("dominant_emotion"),
                    scores=vocal_res.get("distribution") or {},
                    media_timeline=timeline_payload,
                    limitations=[
                        vocal_res.get("disclaimer") or "Vocal prosody reflects acoustic energy/pitch only.",
                        vocal_res.get("unsupported_categories_note") or "",
                    ],
                    error_message=vocal_res.get("reason"),
                )

        live_event_bus.publish(
            "article_emotion_completed",
            {"article_id": article_id, "modalities_updated": list(results.keys())},
        )
        return self.get_article_emotion(article_id) or {}

    def _upsert_media_modality_record(
        self,
        *,
        article_id: str,
        modality: str,
        language: str,
        model_name: str,
        model_version: str,
        status: str,
        dominant_emotion: Optional[str],
        scores: Dict[str, Any],
        media_timeline: Any,
        limitations: List[str],
        error_message: Optional[str],
    ) -> Dict[str, Any]:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            existing = conn.execute(
                "SELECT id FROM article_emotion_analyses WHERE article_id = ? AND modality = ?",
                (article_id, modality),
            ).fetchone()
            if existing:
                rec_id = existing["id"]
                conn.execute(
                    """
                    UPDATE article_emotion_analyses
                    SET language = ?, model_name = ?, model_version = ?, analysis_status = ?,
                        dominant_emotion = ?, scores_json = ?, media_timeline_json = ?,
                        limitations_json = ?, error_message = ?, analyzed_at = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        language, model_name, model_version, status,
                        dominant_emotion, json.dumps(scores),
                        json.dumps(media_timeline, ensure_ascii=False) if media_timeline is not None else None,
                        json.dumps([x for x in limitations if x], ensure_ascii=False),
                        error_message, now_iso, now_iso, rec_id,
                    ),
                )
            else:
                rec_id = f"AEMO-{uuid.uuid4().hex[:10].upper()}"
                conn.execute(
                    """
                    INSERT INTO article_emotion_analyses (
                        id, article_id, modality, language, model_name, model_version,
                        analysis_status, dominant_emotion, scores_json, media_timeline_json,
                        limitations_json, error_message, analyzed_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec_id, article_id, modality, language, model_name, model_version,
                        status, dominant_emotion, json.dumps(scores),
                        json.dumps(media_timeline, ensure_ascii=False) if media_timeline is not None else None,
                        json.dumps([x for x in limitations if x], ensure_ascii=False),
                        error_message, now_iso, now_iso, now_iso,
                    ),
                )
            row = conn.execute("SELECT * FROM article_emotion_analyses WHERE id = ?", (rec_id,)).fetchone()
            return _row_to_modality_dict(dict(row))

    # ------------------------------------------------------------------
    # Retrieval APIs (Single, Batch, Modality-Specific, Backfill, Overview)
    # ------------------------------------------------------------------

    def get_article_emotion(self, article_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve complete 3-modality emotion record for one article (explicitly marking missing media unavailable)."""
        with self.db.connection() as conn:
            art = conn.execute("SELECT id, title, language, publisher FROM live_news_items WHERE id = ?", (article_id,)).fetchone()
            if not art:
                return None
            rows = conn.execute(
                "SELECT * FROM article_emotion_analyses WHERE article_id = ?",
                (article_id,),
            ).fetchall()

        by_mod: Dict[str, Dict[str, Any]] = {r["modality"]: _row_to_modality_dict(dict(r)) for r in rows}
        textual = by_mod.get("textual") or {
            "article_id": article_id,
            "modality": "textual",
            "analysis_status": "pending",
            "dominant_emotion": None,
            "secondary_emotions": [],
            "detected_emotions": [],
            "language": art["language"] or "unknown",
            "model_name": MODEL_NAME,
            "model_version": MODEL_VERSION,
        }
        vocal = by_mod.get("vocal") or {
            "article_id": article_id,
            "modality": "vocal",
            "available": False,
            "analysis_status": "unavailable",
            "reason": "No audio file or broadcast audio track is associated with this article. Vocal emotion is NEVER inferred from text.",
        }
        facial = by_mod.get("facial") or {
            "article_id": article_id,
            "modality": "facial",
            "available": False,
            "analysis_status": "unavailable",
            "reason": "No video stream or facial frames are associated with this article. Facial emotion is NEVER inferred from text.",
        }
        return {
            "article_id": article_id,
            "article_title": art["title"],
            "publisher": art["publisher"],
            "truth_verdict_generated": False,
            "textual_emotion": textual,
            "vocal_emotion": vocal,
            "facial_expression_estimate": facial,
            "available_modalities": [m for m in ("textual", "vocal", "facial") if m in by_mod and by_mod[m].get("analysis_status") == "completed"],
            "disclaimer": "Emotion Intelligence is strictly separate from factual verification and NEVER indicates whether a news article is true or false.",
        }

    def get_article_modality(self, article_id: str, modality: str) -> Optional[Dict[str, Any]]:
        full = self.get_article_emotion(article_id)
        if not full:
            return None
        key_map = {
            "textual": "textual_emotion",
            "text": "textual_emotion",
            "vocal": "vocal_emotion",
            "audio": "vocal_emotion",
            "facial": "facial_expression_estimate",
            "video": "facial_expression_estimate",
        }
        k = key_map.get(modality.lower())
        return full.get(k) if k else None

    def get_batch_article_emotions(self, article_ids: Sequence[str]) -> Dict[str, Dict[str, Any]]:
        ids = [aid for aid in article_ids if aid]
        if not ids:
            return {}
        placeholders = ",".join("?" for _ in ids)
        with self.db.connection() as conn:
            rows = conn.execute(
                f"SELECT * FROM article_emotion_analyses WHERE article_id IN ({placeholders})",
                tuple(ids),
            ).fetchall()

        grouped: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for r in rows:
            d = _row_to_modality_dict(dict(r))
            grouped.setdefault(d["article_id"], {})[d["modality"]] = d

        out: Dict[str, Dict[str, Any]] = {}
        for aid in ids:
            mods = grouped.get(aid, {})
            txt = mods.get("textual")
            out[aid] = {
                "article_id": aid,
                "analysis_status": txt["analysis_status"] if txt else "pending",
                "dominant_emotion": txt.get("dominant_emotion") if txt else None,
                "secondary_emotions": txt.get("secondary_emotions", []) if txt else [],
                "detected_emotions": txt.get("detected_emotions", []) if txt else [],
                "sentiment": txt.get("sentiment") if txt else None,
                "intensity_band": txt.get("intensity_band") if txt else None,
                "subjectivity_label": txt.get("subjectivity_label") if txt else None,
                "language": txt.get("language") if txt else None,
                "model_name": txt.get("model_name", MODEL_NAME) if txt else MODEL_NAME,
                "model_version": txt.get("model_version", MODEL_VERSION) if txt else MODEL_VERSION,
                "headline_tone": (txt.get("headline_emotion") or {}).get("dominant_emotion") if txt else None,
                "body_tone": (txt.get("body_emotion") or {}).get("dominant_emotion") if txt else None,
                "headline_body_comparison": txt.get("headline_body_comparison") if txt else None,
                "analyzed_at": txt.get("analyzed_at") if txt else None,
                "error_message": txt.get("error_message") if txt else None,
                "has_vocal_analysis": "vocal" in mods and mods["vocal"].get("analysis_status") == "completed",
                "has_facial_analysis": "facial" in mods and mods["facial"].get("analysis_status") == "completed",
                "textual_detail": txt,
                "vocal_detail": mods.get("vocal"),
                "facial_detail": mods.get("facial"),
            }
        return out

    def process_pending_articles(self, limit: int = 30, publish_events: bool = False) -> Dict[str, Any]:
        """Backfill existing or newly ingested Live News articles missing completed textual emotion records."""
        with self.db.connection() as conn:
            missing_rows = conn.execute(
                """
                SELECT n.id
                FROM live_news_items n
                LEFT JOIN article_emotion_analyses e
                  ON e.article_id = n.id AND e.modality = 'textual'
                WHERE e.id IS NULL OR e.analysis_status = 'pending'
                ORDER BY n.retrieved_at DESC
                LIMIT ?
                """,
                (max(1, min(limit, 500)),),
            ).fetchall()

        processed = 0
        failed = 0
        for r in missing_rows:
            res = self.analyze_article_textual(r["id"], force=False, publish_events=publish_events)
            if res and res.get("analysis_status") == "failed":
                failed += 1
            elif res:
                processed += 1
        return {"processed": processed, "failed": failed, "checked": len(missing_rows)}

    def get_live_news_emotion_overview(self) -> Dict[str, Any]:
        """
        Real database-backed Live News Emotion Intelligence overview across all stored articles.
        Zero fabricated numbers — computed strictly from `live_news_items` & `article_emotion_analyses`.
        """
        with self.db.connection() as conn:
            total_articles = int(conn.execute("SELECT COUNT(*) AS c FROM live_news_items").fetchone()["c"])
            emo_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT article_id, modality, language, analysis_status, dominant_emotion, detected_emotions_json, sentiment, intensity_band FROM article_emotion_analyses"
                ).fetchall()
            ]

        textual_rows = [r for r in emo_rows if r["modality"] == "textual"]
        vocal_completed = {r["article_id"] for r in emo_rows if r["modality"] == "vocal" and r["analysis_status"] == "completed"}
        facial_completed = {r["article_id"] for r in emo_rows if r["modality"] == "facial" and r["analysis_status"] == "completed"}
        multimodal_ids = vocal_completed | facial_completed

        status_counts = Counter(r["analysis_status"] for r in textual_rows)
        untracked = max(0, total_articles - len(textual_rows))
        awaiting = int(status_counts.get("pending", 0) + status_counts.get("processing", 0) + untracked)
        completed_rows = [r for r in textual_rows if r["analysis_status"] == "completed"]

        dom_counts: Counter = Counter()
        multilabel_counts: Counter = Counter()
        lang_counts: Counter = Counter()
        sent_counts: Counter = Counter()
        int_counts: Counter = Counter()

        for r in completed_rows:
            if r.get("dominant_emotion"):
                dom_counts[r["dominant_emotion"]] += 1
            for emo in _loads_safe(r.get("detected_emotions_json"), []):
                multilabel_counts[emo] += 1
            lang_counts[r.get("language") or "unknown"] += 1
            if r.get("sentiment"):
                sent_counts[r["sentiment"]] += 1
            if r.get("intensity_band"):
                int_counts[r["intensity_band"]] += 1

        distribution_chart = [
            {"emotion": emo, "dominant_count": dom_counts.get(emo, 0), "multilabel_count": multilabel_counts.get(emo, 0)}
            for emo in EMOTION_CATEGORIES
            if dom_counts.get(emo, 0) > 0 or multilabel_counts.get(emo, 0) > 0
        ]
        distribution_chart.sort(key=lambda x: (-x["multilabel_count"], -x["dominant_count"], x["emotion"]))

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "model_name": MODEL_NAME,
            "model_version": MODEL_VERSION,
            "taxonomy_size": len(EMOTION_CATEGORIES),
            "total_live_news_articles": total_articles,
            "analyzed_completed": len(completed_rows),
            "awaiting_analysis": awaiting,
            "failed_analyses": int(status_counts.get("failed", 0)),
            "insufficient_text_count": int(status_counts.get("insufficient_text", 0)),
            "unsupported_language_count": int(status_counts.get("unsupported_language", 0)),
            "language_coverage": {
                "en": int(lang_counts.get("en", 0)),
                "kn": int(lang_counts.get("kn", 0)),
                "mixed": int(lang_counts.get("mixed", 0)),
                "other": int(sum(v for k, v in lang_counts.items() if k not in ("en", "kn", "mixed"))),
            },
            "modality_coverage": {
                "text_only_articles": max(0, len(completed_rows) - len(multimodal_ids)),
                "multimodal_articles": len(multimodal_ids),
                "vocal_analyzed_articles": len(vocal_completed),
                "facial_analyzed_articles": len(facial_completed),
            },
            "sentiment_distribution": dict(sent_counts),
            "intensity_distribution": dict(int_counts),
            "emotion_distribution": distribution_chart,
        }


article_emotion_service = ArticleEmotionService()
