"""
TruthLens 2.8 Unified Multimodal Content Verification Service (Part 2)
----------------------------------------------------------------------
Consolidates ALL 4 verification input types under ONE shared investigation workflow
and ONE strict Database-Only Evidence Engine (`db_only_verification_service`):

  1. Text (`verify_text`)
  2. Images & Screenshots (`verify_image`)
  3. Videos & Video Clips (`verify_video` — uploaded file OR SSRF-safe public media URL)
  4. URLs (`verify_url` — SSRF + redirect + robots.txt compliant article/media extraction)

MANDATORY INTEGRITY & SAFETY GUARANTEES:
  - Published news stored in TruthLens (`live_news_items`) is the SOLE verification
    evidence source. Zero external web search, zero Wikipedia fallback.
  - Self-articles, exact canonical URL matches, and near-verbatim duplicates are
    excluded from independent corroboration.
  - Anonymous Community Signals are NEVER counted as published-news evidence.
  - Information DNA is provenance metadata, NOT proof of truth.
  - Image & Video forensic screening explicitly separates visible text, media metadata,
    DB-verifiable news evidence, Signal-Level forensic indicators, and unverified gaps.
  - NEVER claims media is authentic merely because no manipulation indicator was detected.
  - NEVER claims a video is a deepfake solely from metadata or ELA indicators.
  - NEVER bypasses robots.txt Disallow directives, authentication, or paywalls.
  - Exact 6 database-only verdicts + exact insufficient-evidence wording:
      "No sufficient matching evidence found in the current TruthLens database."
"""

from __future__ import annotations

import hashlib
import html
import json
import logging
import re
import tempfile
import time
import urllib.robotparser
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import cv2
import numpy as np
from fastapi import HTTPException
from PIL import Image

from ..core.config import settings
from ..core.security import safe_http_get, validate_external_url
from ..db.database import TruthLensDatabase, db
from .article_provenance_utils import canonical_url
from .audio_analysis_service import audio_analysis_service
from .db_only_verification_service import (
    DB_COVERAGE_DISCLAIMER,
    DB_INSUFFICIENT_MESSAGE,
    DB_VERDICT_INSUFFICIENT,
    DB_VERDICT_OPINION,
    DatabaseOnlyVerificationService,
    db_only_verification_service,
)
from .deepfake_service import deepfake_service
from .history_service import HistoryService, history_service
from .image_analysis_service import image_analysis_service
from .multilingual_service import multilingual_service
from .source_diversity_service import classify_parent_organization
from .video_analysis_service import video_analysis_service

logger = logging.getLogger("truthlens.multimodal_verify")

_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(r"<(script|style|noscript|svg)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_OG_TITLE_RE = re.compile(
    r'<meta[^>]+(?:property|name)=["\'](?:og:title|twitter:title)["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_PUB_DATE_RE = re.compile(
    r'(?:property|name)=["\'](?:article:published_time|publishdate|pubdate|DC\.date\.issued|datePublished)["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_JSONLD_DATE_RE = re.compile(r'"datePublished"\s*:\s*"([^"]{8,40})"', re.IGNORECASE)
_TIME_TAG_RE = re.compile(r'<time[^>]+datetime=["\']([^"\']{8,40})["\']', re.IGNORECASE)
_CANONICAL_LINK_RE = re.compile(
    r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_PARAGRAPH_RE = re.compile(r"<p[^>]*>(.*?)</p>", re.IGNORECASE | re.DOTALL)

PAYWALL_HINTS = (
    "subscribe to continue reading",
    "this article is for subscribers",
    "sign in to read",
    "create a free account to continue",
    "paywall",
    "already a subscriber",
    "you have reached your limit of free articles",
)


def compute_dhash(pil_img: Image.Image, hash_size: int = 8) -> str:
    """
    Compute genuine 64-bit perceptual difference hash (dHash).
    Resizes to (hash_size + 1, hash_size) grayscale and compares adjacent horizontal pixels.
    Returns a 16-character hexadecimal string.
    """
    gray = pil_img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = np.asarray(gray, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    bits = 0
    for val in diff.flatten():
        bits = (bits << 1) | int(bool(val))
    return f"{bits:0{hash_size * hash_size // 4}x}"


def hamming_distance_hex(hex_a: str, hex_b: str) -> int:
    """Compute exact Hamming distance between two equal-length hex dHash strings."""
    try:
        return (int(hex_a, 16) ^ int(hex_b, 16)).bit_count()
    except Exception:
        return 64


def _strip_html_text(raw: str) -> str:
    if not raw:
        return ""
    no_scripts = _SCRIPT_STYLE_RE.sub(" ", raw)
    unescaped = html.unescape(no_scripts)
    cleaned = _TAG_RE.sub(" ", unescaped)
    return multilingual_service.normalize_text(cleaned)


def _domain_to_publisher_label(url: str) -> str:
    try:
        host = (urlparse(url).hostname or "").lower()
        if host.startswith("www."):
            host = host[4:]
        return host or "Unknown Domain"
    except Exception:
        return "Unknown Domain"


class MultimodalVerificationService:
    """
    Unified TruthLens 2.8 Multimodal Verification Engine covering Text, Images, Videos, and URLs
    strictly against stored TruthLens published news (`live_news_items`).
    """

    def __init__(
        self,
        database: Optional[TruthLensDatabase] = None,
        db_verifier: Optional[DatabaseOnlyVerificationService] = None,
        history: Optional[HistoryService] = None,
    ):
        self.db = database or db
        self.db_verifier = db_verifier or (
            DatabaseOnlyVerificationService(database=self.db) if database else db_only_verification_service
        )
        self.history = history or (HistoryService(database=self.db) if database else history_service)

    # ------------------------------------------------------------------
    # Capabilities
    # ------------------------------------------------------------------

    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "service": "TruthLens 2.8 Unified Multimodal Verification",
            "verification_mode": "STRICT_DATABASE_ONLY",
            "supported_input_types": ["text", "image", "video", "url"],
            "external_search_invoked": False,
            "community_reports_used_as_news_evidence": False,
            "image_capabilities": image_analysis_service.get_capabilities(),
            "video_capabilities": video_analysis_service.get_capabilities(),
            "forensic_screening": deepfake_service.get_capabilities(),
            "perceptual_duplicate_detection": {
                "available": True,
                "algorithm": "64-bit dHash (Hamming threshold <= 8 bits)",
                "scope": "Compares uploaded images and video keyframes against previously stored TruthLens media hashes.",
            },
            "url_safety": {
                "ssrf_protection": True,
                "per_hop_redirect_validation": True,
                "robots_txt_respected": True,
                "paywall_bypass": False,
            },
        }

    # ------------------------------------------------------------------
    # Perceptual Duplicate & Reused Footage Screening (`uploaded_media`)
    # ------------------------------------------------------------------

    def _find_perceptual_matches(
        self,
        query_hashes: List[Dict[str, Any]],
        exclude_sha256: Optional[str] = None,
        max_hamming: int = 8,
    ) -> Dict[str, Any]:
        """Compare one or more 64-bit dHashes against stored `uploaded_media.metadata_json`."""
        matches: List[Dict[str, Any]] = []
        scanned = 0
        try:
            with self.db.connection() as conn:
                rows = conn.execute(
                    """
                    SELECT id, investigation_id, modality, original_filename, sha256, metadata_json, created_at
                    FROM uploaded_media
                    ORDER BY created_at DESC
                    LIMIT 250
                    """
                ).fetchall()
        except Exception as exc:
            logger.warning("Perceptual duplicate lookup skipped: %s", exc)
            return {
                "status": "unavailable",
                "compared_media_count": 0,
                "matches": [],
                "duplicate_or_reused_detected": False,
            }

        for row in rows:
            r = dict(row)
            scanned += 1
            if exclude_sha256 and r.get("sha256") == exclude_sha256:
                matches.append(
                    {
                        "matched_media_id": r["id"],
                        "matched_investigation_id": r.get("investigation_id"),
                        "matched_modality": r.get("modality"),
                        "matched_filename": r.get("original_filename"),
                        "matched_created_at": r.get("created_at"),
                        "match_type": "exact_file_sha256_duplicate",
                        "hamming_distance": 0,
                        "query_timestamp_sec": query_hashes[0].get("timestamp_sec") if query_hashes else None,
                        "matched_timestamp_sec": None,
                    }
                )
                continue

            try:
                meta = json.loads(r.get("metadata_json") or "{}")
            except Exception:
                meta = {}

            stored_hashes: List[Dict[str, Any]] = []
            if meta.get("perceptual_dhash"):
                stored_hashes.append({"dhash": meta["perceptual_dhash"], "timestamp_sec": None})
            for kf in meta.get("keyframe_dhashes") or []:
                if isinstance(kf, dict) and kf.get("dhash"):
                    stored_hashes.append({"dhash": kf["dhash"], "timestamp_sec": kf.get("timestamp_sec")})

            best_hit: Optional[Dict[str, Any]] = None
            for qh in query_hashes:
                for sh in stored_hashes:
                    dist = hamming_distance_hex(qh["dhash"], sh["dhash"])
                    if dist <= max_hamming:
                        if best_hit is None or dist < best_hit["hamming_distance"]:
                            best_hit = {
                                "matched_media_id": r["id"],
                                "matched_investigation_id": r.get("investigation_id"),
                                "matched_modality": r.get("modality"),
                                "matched_filename": r.get("original_filename"),
                                "matched_created_at": r.get("created_at"),
                                "match_type": (
                                    "exact_visual_match"
                                    if dist == 0
                                    else "near_duplicate_or_reused_footage"
                                ),
                                "hamming_distance": dist,
                                "query_timestamp_sec": qh.get("timestamp_sec"),
                                "matched_timestamp_sec": sh.get("timestamp_sec"),
                            }
            if best_hit:
                matches.append(best_hit)

        matches.sort(key=lambda m: m["hamming_distance"])
        return {
            "status": "ok",
            "algorithm": "64-bit dHash + SHA-256",
            "hamming_threshold": max_hamming,
            "compared_media_count": scanned,
            "duplicate_or_reused_detected": len(matches) > 0,
            "matches": matches[:10],
        }

    def _record_uploaded_media(
        self,
        investigation_id: str,
        user_id: Optional[str],
        modality: str,
        file_meta: Dict[str, Any],
        extra_metadata: Dict[str, Any],
    ) -> str:
        media_id = f"MED-{uuid.uuid4().hex[:10].upper()}"
        now_iso = datetime.now(timezone.utc).isoformat()
        try:
            with self.db.connection() as conn:
                conn.execute(
                    """
                    INSERT INTO uploaded_media (
                        id, investigation_id, user_id, modality, original_filename,
                        stored_filename, mime_type, size_bytes, sha256, metadata_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        media_id,
                        investigation_id,
                        user_id,
                        modality,
                        file_meta.get("original_filename", "upload"),
                        file_meta.get("stored_filename", "temp_deleted"),
                        file_meta.get("mime_type", "application/octet-stream"),
                        int(file_meta.get("size_bytes", 0)),
                        file_meta.get("sha256", ""),
                        json.dumps(extra_metadata, ensure_ascii=False),
                        now_iso,
                    ),
                )
        except Exception as exc:
            logger.warning("Failed to record uploaded_media metadata: %s", exc)
        return media_id

    # ------------------------------------------------------------------
    # Unified Result Packaging & History Persistence
    # ------------------------------------------------------------------

    def _build_unified_investigation(
        self,
        *,
        input_type: str,
        title: str,
        original_input: str,
        source_url: Optional[str],
        requested_language: str,
        db_result: Optional[Dict[str, Any]],
        media_analysis: Optional[Dict[str, Any]] = None,
        url_analysis: Optional[Dict[str, Any]] = None,
        extra_limitations: Optional[List[str]] = None,
        investigation_status: str = "completed",
        user_id: Optional[str] = None,
        persist_history: bool = True,
    ) -> Dict[str, Any]:
        inv_id = f"INV-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
        created_at = datetime.now(timezone.utc).isoformat()

        det_lang_info = multilingual_service.detect_language(original_input or title or "")
        if db_result:
            overall_verdict = db_result["overall_verdict"]
            explanation = db_result["explanation"]
            claims_raw = db_result.get("claims") or []
            supporting = db_result.get("supporting_database_reports") or []
            contradicting = db_result.get("contradicting_database_reports") or []
            context_reps = db_result.get("context_database_reports") or []
            indep_paths = db_result.get("independent_reporting_paths") or []
            indep_count = int(db_result.get("independent_reporting_paths_count") or 0)
            syndicated_excl = int(db_result.get("syndicated_or_dependent_matches_not_double_counted") or 0)
            scanned_count = int(db_result.get("eligible_database_articles_scanned") or 0)
            compared_count = int(db_result.get("compared_database_articles_count") or 0)
            discrepancy_summary = db_result.get("discrepancy_summary") or {}
            excluded_dups = db_result.get("excluded_duplicate_articles") or []
            missing_ev = list(db_result.get("missing_evidence") or [])
            base_limitations = list(db_result.get("limitations") or [])
        else:
            overall_verdict = DB_VERDICT_INSUFFICIENT
            explanation = DB_INSUFFICIENT_MESSAGE
            claims_raw = []
            supporting = []
            contradicting = []
            context_reps = []
            indep_paths = []
            indep_count = 0
            syndicated_excl = 0
            scanned_count = 0
            compared_count = 0
            discrepancy_summary = {}
            excluded_dups = []
            missing_ev = [DB_INSUFFICIENT_MESSAGE]
            base_limitations = [DB_COVERAGE_DISCLAIMER]

        limitations = base_limitations + [x for x in (extra_limitations or []) if x not in base_limitations]

        # Normalize claims into both the unified TruthLens 2.8 schema AND history_service-compatible keys
        normalized_claims: List[Dict[str, Any]] = []
        for idx, clm in enumerate(claims_raw):
            ev_list: List[Dict[str, Any]] = []
            for bucket, stance_name in (
                (clm.get("supporting_reports") or [], "supports"),
                (clm.get("contradicting_reports") or [], "contradicts"),
                (clm.get("context_reports") or [], "context"),
            ):
                for item in bucket:
                    ev_list.append(
                        {
                            "article_id": item.get("article_id"),
                            "title": item.get("title"),
                            "publisher": item.get("publisher"),
                            "source_url": item.get("source_url"),
                            "source_category": "published_news_database",
                            "published_at": item.get("published_at"),
                            "retrieved_at": item.get("retrieved_at"),
                            "publication_date": item.get("published_at"),
                            "retrieval_date": item.get("retrieved_at"),
                            "excerpt": item.get("relevant_excerpt") or item.get("excerpt") or "",
                            "relevant_excerpt": item.get("relevant_excerpt") or item.get("excerpt") or "",
                            "matched_claim": item.get("matched_claim") or clm.get("text"),
                            "stance": stance_name,
                            "evidence_relationship": item.get("evidence_relationship"),
                            "discrepancy_classification": item.get("discrepancy_classification"),
                            "source_independence_classification": item.get("source_independence_classification"),
                            "is_independent": bool(item.get("is_independent_source", True)),
                            "relevance_score": float(item.get("relevance_score", 0.0)),
                            "explanation": item.get("discrepancy_explanation") or item.get("dna_dependency_explanation") or "",
                        }
                    )

            is_abstained = clm.get("verdict") in (DB_VERDICT_INSUFFICIENT, DB_VERDICT_OPINION)
            normalized_claims.append(
                {
                    "claim_index": idx,
                    "text": clm.get("text", ""),
                    "language": clm.get("language", det_lang_info["code"]),
                    "statement_type": clm.get("statement_type", "factual_claim"),
                    "is_checkable": clm.get("verdict") != DB_VERDICT_OPINION,
                    "verdict": clm.get("verdict", DB_VERDICT_INSUFFICIENT),
                    "reasoning_summary": clm.get("reasoning", ""),
                    "subject": clm.get("subject"),
                    "predicate": clm.get("predicate"),
                    "object": clm.get("object"),
                    "entities": clm.get("entities") or {},
                    "dates": clm.get("dates") or [],
                    "locations": clm.get("locations") or [],
                    "quantities": clm.get("quantities") or [],
                    "attributions": clm.get("attributions") or [],
                    "conditional_or_ambiguous": bool(clm.get("conditional_or_ambiguous", False)),
                    "independent_supporting_paths": int(clm.get("independent_supporting_paths", 0)),
                    "independent_contradicting_paths": int(clm.get("independent_contradicting_paths", 0)),
                    "supporting_reports": clm.get("supporting_reports") or [],
                    "contradicting_reports": clm.get("contradicting_reports") or [],
                    "context_reports": clm.get("context_reports") or [],
                    "evaluated_evidence": ev_list,
                    "sufficiency": {
                        "sufficiency_level": "abstained" if is_abstained else "database_matched",
                        "abstained": is_abstained,
                    },
                    "limitations": limitations,
                }
            )

        # Build unified flat evidence list with exact excerpts, publisher, timestamps & independence
        all_evidence: List[Dict[str, Any]] = []
        seen_ev: set = set()
        for bucket, bucket_stance in (
            (supporting, "supports"),
            (contradicting, "contradicts"),
            (context_reps, "context"),
        ):
            for rep in bucket:
                aid = rep.get("article_id")
                key = (aid, bucket_stance)
                if key in seen_ev:
                    continue
                seen_ev.add(key)
                all_evidence.append(
                    {
                        "article_id": aid,
                        "title": rep.get("title"),
                        "publisher": rep.get("publisher"),
                        "parent_organization": classify_parent_organization(
                            rep.get("publisher") or "", rep.get("source_url")
                        )["parent_org"],
                        "source_url": rep.get("source_url"),
                        "published_at": rep.get("published_at"),
                        "retrieved_at": rep.get("retrieved_at"),
                        "relevant_excerpt": rep.get("relevant_excerpt") or rep.get("excerpt") or "",
                        "matched_claim": rep.get("matched_claim"),
                        "stance": bucket_stance,
                        "evidence_relationship": rep.get("evidence_relationship"),
                        "discrepancy_classification": rep.get("discrepancy_classification"),
                        "discrepancy_explanation": rep.get("discrepancy_explanation"),
                        "source_independence_classification": rep.get("source_independence_classification"),
                        "is_independent_source": bool(rep.get("is_independent_source", True)),
                        "relevance_score": float(rep.get("relevance_score", 0.0)),
                    }
                )

        payload: Dict[str, Any] = {
            "investigation_id": inv_id,
            "created_at": created_at,
            "input_type": input_type,
            "title": title[:220],
            "original_input": original_input,
            "original_input_reference": source_url or (
                (media_analysis or {}).get("file_metadata", {}).get("original_filename")
                if media_analysis
                else title[:140]
            ),
            "source_url": source_url,
            "detected_language": det_lang_info,
            "requested_language": requested_language,
            "investigation_status": investigation_status,
            "verification_mode": "STRICT_DATABASE_ONLY",
            "external_search_invoked": False,
            "community_reports_used_as_news_evidence": False,
            "self_article_excluded": True,
            "overall_verdict": overall_verdict,
            "reasoning_summary": explanation,
            "insufficient_evidence_message": DB_INSUFFICIENT_MESSAGE if overall_verdict == DB_VERDICT_INSUFFICIENT else None,
            "database_coverage_disclaimer": DB_COVERAGE_DISCLAIMER,
            "eligible_database_articles_scanned": scanned_count,
            "compared_database_articles_count": compared_count,
            "independent_reporting_paths_count": indep_count,
            "independent_reporting_paths": indep_paths,
            "syndicated_or_dependent_matches_not_double_counted": syndicated_excl,
            "excluded_duplicate_articles": excluded_dups,
            "discrepancy_summary": discrepancy_summary,
            "claims": normalized_claims,
            "relevant_evidence": all_evidence,
            "supporting_evidence": supporting,
            "contradicting_evidence": contradicting,
            "context_evidence": context_reps,
            "missing_evidence": missing_ev,
            "media_analysis": media_analysis,
            "url_analysis": url_analysis,
            "confidence_and_uncertainty": {
                "calibrated_probability_available": False,
                "reason": (
                    "TruthLens 2.8 does not invent calibrated confidence percentages because the 500-claim "
                    "dual-human-annotated bilingual benchmark is pending human data collection. "
                    "Assess evidence strength via independent reporting paths, verbatim excerpts, and timestamps."
                ),
            },
            "limitations": limitations,
            "provenance": {
                "engine_version": "truthlens-2.8-multimodal-db-only",
                "verification_source": "local_published_news_database_only",
                "ml_models_status": {
                    "ocr_easyocr": image_analysis_service.get_capabilities()["easyocr_en_kn"],
                    "asr_whisper": audio_analysis_service.get_capabilities()["whisper_asr"],
                    "neural_deepfake_checkpoint": deepfake_service.get_capabilities()["neural_face_manipulation_classifier"],
                },
            },
        }

        if persist_history:
            saved_meta = self.history.save_investigation(payload, user_id=user_id)
            payload["share_token"] = saved_meta["share_token"]
            payload["report_id"] = saved_meta["report_id"]
            payload["saved_to_history"] = True
        else:
            payload["saved_to_history"] = False

        return payload

    # ------------------------------------------------------------------
    # A. Text Claim Verification
    # ------------------------------------------------------------------

    def verify_text(
        self,
        text: str,
        title: Optional[str] = None,
        language: str = "auto",
        user_id: Optional[str] = None,
        persist_history: bool = True,
    ) -> Dict[str, Any]:
        cleaned = multilingual_service.normalize_text(text)
        if len(cleaned) < 5:
            raise HTTPException(status_code=400, detail="Please enter at least 5 characters of text to verify.")
        eff_title = (title or "").strip() or cleaned[:120]
        db_res = self.db_verifier.verify_claims_against_database(
            title=eff_title,
            content_text=cleaned,
            language=language,
            publisher="User Text Submission",
        )
        return self._build_unified_investigation(
            input_type="text",
            title=eff_title,
            original_input=cleaned,
            source_url=None,
            requested_language=language,
            db_result=db_res,
            user_id=user_id,
            persist_history=persist_history,
        )

    # ------------------------------------------------------------------
    # B. Image & Screenshot Verification
    # ------------------------------------------------------------------

    def verify_image(
        self,
        image_path: Path,
        file_meta: Dict[str, Any],
        caption: Optional[str] = None,
        language: str = "auto",
        user_id: Optional[str] = None,
        persist_history: bool = True,
    ) -> Dict[str, Any]:
        try:
            pil_img = Image.open(image_path)
            width, height = pil_img.size
            img_format = pil_img.format or "unknown"
            exif = image_analysis_service._extract_exif(pil_img)
            dhash_val = compute_dhash(pil_img)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Uploaded image could not be decoded safely ({type(exc).__name__}).")

        # 1. OCR extraction
        ocr = image_analysis_service._run_ocr(image_path)
        ocr_text = (ocr.get("extracted_text") or "").strip()

        # 2. Perceptual duplicate detection against stored TruthLens media
        perceptual = self._find_perceptual_matches(
            [{"dhash": dhash_val, "timestamp_sec": None}],
            exclude_sha256=file_meta.get("sha256"),
        )

        # 3. Signal-Level forensic screening (YuNet faces, ELA, noise, EXIF software tags)
        forensic = deepfake_service.analyze_image(image_path, file_meta, user_id=user_id)

        # 4. Strict DB-only claim verification on visible OCR text + optional user caption
        combined_text_parts = []
        if ocr_text:
            combined_text_parts.append(ocr_text)
        if caption and caption.strip():
            combined_text_parts.append(caption.strip())
        combined_claim_text = " ".join(combined_text_parts).strip()

        db_res: Optional[Dict[str, Any]] = None
        if combined_claim_text:
            db_res = self.db_verifier.verify_claims_against_database(
                title=f"Image Claim Check: {file_meta.get('original_filename', 'upload')}",
                content_text=combined_claim_text,
                language=language,
                publisher="Uploaded Image / Screenshot",
            )

        what_remains_unverified = [
            "Absence of detected ELA, noise, or metadata anomalies NEVER proves an image is authentic or unedited.",
            "No validated FaceForensics++/DFDC neural manipulation classifier checkpoint is installed locally.",
            "Visual objects/scenes not captured as text cannot be independently fact-checked without reverse image search across external archives.",
        ]
        if not ocr_text:
            what_remains_unverified.insert(
                0,
                "No readable text was extracted from the image via OCR; without text or caption context, factual claims cannot be checked against stored news.",
            )

        media_analysis = {
            "modality": "image",
            "file_metadata": file_meta,
            "perceptual_dhash": dhash_val,
            "visible_text_in_image": {
                "ocr_status": ocr.get("status"),
                "ocr_engine": ocr.get("engine"),
                "extracted_text": ocr_text,
                "blocks": ocr.get("blocks") or [],
                "reason": ocr.get("reason"),
            },
            "what_image_depicts": {
                "width": width,
                "height": height,
                "format": img_format,
                "faces_detected": (forensic.get("face_detection") or {}).get("face_count", 0),
                "face_detector": (forensic.get("face_detection") or {}).get("detector_used"),
                "exif_metadata": exif,
                "note": "TruthLens reports only directly measured image dimensions, EXIF tags, and detected faces—it does not guess unverified scene semantics.",
            },
            "perceptual_duplicate_screening": perceptual,
            "forensic_indicators": {
                "screening_label": "Signal-Level Forensic Screening (NOT definitive authenticity proof)",
                "scan_id": forensic.get("scan_id"),
                "verdict": forensic.get("verdict"),
                "risk_level": forensic.get("risk_level"),
                "indicators": forensic.get("indicators") or [],
                "ela_metrics": {
                    k: v
                    for k, v in (forensic.get("ela_analysis") or {}).items()
                    if k != "ela_heatmap_data_url"
                },
                "ela_heatmap_data_url": (forensic.get("ela_analysis") or {}).get("ela_heatmap_data_url"),
                "noise_consistency": forensic.get("noise_consistency"),
                "exif_audit": forensic.get("exif_audit"),
                "neural_deepfake_classifier": forensic.get("neural_classifier_status"),
            },
            "what_remains_unverified": what_remains_unverified,
        }

        result = self._build_unified_investigation(
            input_type="image",
            title=f"Image Verification: {file_meta.get('original_filename', 'image')}",
            original_input=combined_claim_text or f"[Image: {file_meta.get('original_filename', 'upload')}]",
            source_url=None,
            requested_language=language,
            db_result=db_res,
            media_analysis=media_analysis,
            extra_limitations=what_remains_unverified,
            user_id=user_id,
            persist_history=persist_history,
        )
        if persist_history:
            self._record_uploaded_media(
                investigation_id=result["investigation_id"],
                user_id=user_id,
                modality="image",
                file_meta=file_meta,
                extra_metadata={
                    "perceptual_dhash": dhash_val,
                    "width": width,
                    "height": height,
                    "ocr_chars": len(ocr_text),
                },
            )
        return result

    # ------------------------------------------------------------------
    # C. Video & Video Clip Verification (File OR Public Video URL)
    # ------------------------------------------------------------------

    def verify_video(
        self,
        video_path: Path,
        file_meta: Dict[str, Any],
        source_url: Optional[str] = None,
        transcript_hint: Optional[str] = None,
        language: str = "auto",
        max_frames: int = 8,
        user_id: Optional[str] = None,
        persist_history: bool = True,
    ) -> Dict[str, Any]:
        bounded_frames = max(2, min(int(max_frames), 10))
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise HTTPException(status_code=400, detail="Uploaded video file is unreadable, corrupted, or in an unsupported codec.")

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        if width <= 0 or height <= 0:
            cap.release()
            raise HTTPException(status_code=400, detail="Video contains no decodable image frames.")

        duration_sec = round(total_frames / fps, 2) if fps > 0 and total_frames > 0 else 0.0
        indices = (
            sorted({int(round(i * max(total_frames - 1, 0) / max(bounded_frames - 1, 1))) for i in range(bounded_frames)})
            if total_frames > 0
            else list(range(bounded_frames))
        )

        keyframes: List[Dict[str, Any]] = []
        keyframe_dhashes: List[Dict[str, Any]] = []
        frame_ocr_segments: List[Dict[str, Any]] = []
        prev_hist = None

        with tempfile.TemporaryDirectory(prefix="tl_mm_vid_") as tmpdir:
            tmp_dir_p = Path(tmpdir)
            for idx_pos, f_idx in enumerate(indices):
                cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
                ok, frame_bgr = cap.read()
                if not ok or frame_bgr is None:
                    continue
                ts = round(f_idx / fps, 2) if fps > 0 else float(idx_pos)
                rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                pil_f = Image.fromarray(rgb)
                dhash_f = compute_dhash(pil_f)

                # Simple genuine HSV histogram delta for scene-transition cues
                hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
                hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
                cv2.normalize(hist, hist)
                scene_delta = 0.0
                if prev_hist is not None:
                    corr = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL))
                    scene_delta = round(max(0.0, 1.0 - corr), 3)
                prev_hist = hist

                # Run OCR on up to 4 representative keyframes for latency safety
                ocr_txt = ""
                ocr_status = "skipped_frame_budget"
                if idx_pos < 4:
                    frame_png = tmp_dir_p / f"kf_{idx_pos}.png"
                    pil_f.save(frame_png, format="PNG")
                    ocr_res = image_analysis_service._run_ocr(frame_png)
                    ocr_status = ocr_res.get("status", "unavailable")
                    ocr_txt = (ocr_res.get("extracted_text") or "").strip()
                    if ocr_txt:
                        frame_ocr_segments.append(
                            {
                                "frame_index": f_idx,
                                "timestamp_sec": ts,
                                "text": ocr_txt,
                                "engine": ocr_res.get("engine"),
                            }
                        )

                keyframe_dhashes.append({"timestamp_sec": ts, "frame_index": f_idx, "dhash": dhash_f})
                keyframes.append(
                    {
                        "frame_index": f_idx,
                        "timestamp_sec": ts,
                        "dhash": dhash_f,
                        "scene_change_score": scene_delta,
                        "is_scene_boundary": bool(idx_pos == 0 or scene_delta >= 0.35),
                        "ocr_status": ocr_status,
                        "ocr_text": ocr_txt or None,
                    }
                )
            cap.release()

            if not keyframes:
                raise HTTPException(status_code=400, detail="Could not extract any keyframes from the video.")

            # Extract audio via bounded FFmpeg (`imageio_ffmpeg` supported!) & transcribe
            wav_path = tmp_dir_p / "extracted_audio.wav"
            audio_ext = video_analysis_service._extract_audio_ffmpeg(video_path, wav_path)
            if audio_ext.get("status") == "ok":
                asr = audio_analysis_service._transcribe(wav_path, language_hint=language)
            else:
                asr = {
                    "status": audio_ext.get("status", "unavailable"),
                    "engine": None,
                    "language": None,
                    "full_text": "",
                    "segments": [],
                    "reason": audio_ext.get("reason"),
                }

        # Perceptual duplicate / reused-footage screening across keyframes
        perceptual = self._find_perceptual_matches(
            keyframe_dhashes,
            exclude_sha256=file_meta.get("sha256"),
        )

        # Signal-Level temporal forensic screening (NEVER labels deepfake solely from ELA/metadata!)
        forensic = deepfake_service.analyze_video(
            video_path, file_meta, max_frames=min(bounded_frames, 8), user_id=user_id
        )

        # Cross-modal text aggregation (spoken transcript + visible on-screen OCR + optional hint)
        spoken_text = (asr.get("full_text") or "").strip()
        ocr_joined = " ".join(seg["text"] for seg in frame_ocr_segments).strip()
        parts: List[str] = []
        if spoken_text:
            parts.append(spoken_text)
        if ocr_joined:
            parts.append(ocr_joined)
        if transcript_hint and transcript_hint.strip():
            parts.append(transcript_hint.strip())
        combined_text = " ".join(parts).strip()

        db_res: Optional[Dict[str, Any]] = None
        if combined_text:
            db_res = self.db_verifier.verify_claims_against_database(
                title=f"Video Claim Check: {file_meta.get('original_filename', 'video')}",
                content_text=combined_text,
                source_url=source_url,
                language=language,
                publisher="Uploaded Video Clip",
            )

        # Timestamped claim timeline combining spoken ASR segments + on-screen OCR frames
        timestamped_segments: List[Dict[str, Any]] = []
        for s in asr.get("segments") or []:
            timestamped_segments.append(
                {
                    "modality": "spoken_audio",
                    "start_sec": s.get("start_sec"),
                    "end_sec": s.get("end_sec"),
                    "text": s.get("text"),
                }
            )
        for o in frame_ocr_segments:
            timestamped_segments.append(
                {
                    "modality": "on_screen_ocr",
                    "start_sec": o.get("timestamp_sec"),
                    "end_sec": o.get("timestamp_sec"),
                    "text": o.get("text"),
                }
            )
        timestamped_segments.sort(key=lambda x: float(x.get("start_sec") or 0.0))

        video_limitations = [
            "An isolated video keyframe does NOT prove the full context of a video clip.",
            "Signal-level temporal, metadata, or ELA indicators NEVER alone prove a video is a deepfake or authentic.",
            "No validated FaceForensics++/DFDC neural deepfake classifier checkpoint is installed locally.",
        ]
        if asr.get("language_warning"):
            video_limitations.append(asr["language_warning"])
        if not combined_text:
            video_limitations.append(
                "No spoken transcript or readable on-screen text was extracted; factual claims could not be matched against stored news."
            )

        media_analysis = {
            "modality": "video",
            "file_metadata": file_meta,
            "video_metadata": {
                "width": width,
                "height": height,
                "fps": round(fps, 2),
                "total_frames": total_frames,
                "duration_seconds": duration_sec,
                "sampled_keyframes_count": len(keyframes),
            },
            "keyframes_and_scenes": keyframes,
            "audio_extraction": audio_ext,
            "speech_transcription": asr,
            "on_screen_ocr_segments": frame_ocr_segments,
            "timestamped_content_segments": timestamped_segments,
            "reused_footage_screening": perceptual,
            "forensic_indicators": {
                "screening_label": "Signal-Level Temporal Forensic Screening (NOT a neural deepfake verdict)",
                "scan_id": forensic.get("scan_id"),
                "verdict": forensic.get("verdict"),
                "risk_level": forensic.get("risk_level"),
                "indicators": forensic.get("indicators") or [],
                "temporal_metrics": forensic.get("temporal_metrics"),
                "neural_deepfake_classifier": forensic.get("neural_classifier_status"),
            },
            "what_remains_unverified": video_limitations,
        }

        result = self._build_unified_investigation(
            input_type="video",
            title=f"Video Verification: {file_meta.get('original_filename', 'video')}",
            original_input=combined_text or f"[Video: {file_meta.get('original_filename', 'upload')}]",
            source_url=source_url,
            requested_language=language,
            db_result=db_res,
            media_analysis=media_analysis,
            extra_limitations=video_limitations,
            user_id=user_id,
            persist_history=persist_history,
        )
        if persist_history:
            self._record_uploaded_media(
                investigation_id=result["investigation_id"],
                user_id=user_id,
                modality="video",
                file_meta=file_meta,
                extra_metadata={
                    "duration_seconds": duration_sec,
                    "width": width,
                    "height": height,
                    "keyframe_dhashes": keyframe_dhashes,
                },
            )
        return result

    # ------------------------------------------------------------------
    # D. URL Verification (SSRF + Redirects + robots.txt + Self-Exclusion)
    # ------------------------------------------------------------------

    def _check_robots_allowed(self, url: str) -> Tuple[bool, Optional[str]]:
        """Check origin robots.txt respectfully via SSRF-safe GET; never bypasses Disallow."""
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        try:
            resp = safe_http_get(
                robots_url,
                timeout=4.0,
                max_redirects=2,
                headers={"User-Agent": "TruthLens-Verifier/2.8"},
            )
            if resp.status_code == 200 and resp.text:
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(resp.text.splitlines())
                allowed = rp.can_fetch("TruthLens-Verifier", url) and rp.can_fetch("*", url)
                if not allowed:
                    return False, f"Origin robots.txt disallows automated fetching of {parsed.path or '/'}."
        except Exception:
            # If robots.txt does not exist (404) or times out, standard practice allows fetching public pages
            pass
        return True, None

    def _extract_article_from_html(self, raw_html: str, final_url: str) -> Dict[str, Any]:
        og_m = _OG_TITLE_RE.search(raw_html)
        title_m = _TITLE_RE.search(raw_html)
        title = _strip_html_text(og_m.group(1) if og_m else (title_m.group(1) if title_m else ""))[:260]

        pub_date = None
        for pat in (_PUB_DATE_RE, _JSONLD_DATE_RE, _TIME_TAG_RE):
            m = pat.search(raw_html)
            if m:
                pub_date = m.group(1).strip()
                break

        canon_m = _CANONICAL_LINK_RE.search(raw_html)
        canon_raw = canon_m.group(1).strip() if canon_m else final_url

        paragraphs = []
        for pm in _PARAGRAPH_RE.finditer(raw_html):
            ptxt = _strip_html_text(pm.group(1))
            if len(ptxt) >= 35:
                paragraphs.append(ptxt)
            if len(paragraphs) >= 18:
                break
        body_text = " ".join(paragraphs).strip()
        if not body_text:
            body_text = _strip_html_text(raw_html)[:3000]

        low_html = raw_html.lower()
        paywall_detected = any(h in low_html for h in PAYWALL_HINTS) and len(body_text) < 400
        return {
            "title": title or _domain_to_publisher_label(final_url),
            "published_at": pub_date,
            "canonical_url": canonical_url(canon_raw) or canonical_url(final_url),
            "extracted_text": body_text[:6000],
            "paragraph_count": len(paragraphs),
            "paywall_detected": paywall_detected,
        }

    def verify_url(
        self,
        url: str,
        language: str = "auto",
        manual_fallback_text: Optional[str] = None,
        user_id: Optional[str] = None,
        persist_history: bool = True,
    ) -> Dict[str, Any]:
        # 1. Strict SSRF validation
        cleaned_url = validate_external_url(url)
        domain = _domain_to_publisher_label(cleaned_url)
        org_meta = classify_parent_organization(domain, cleaned_url)
        norm_canon = canonical_url(cleaned_url)

        # 2. Check if this URL is ALREADY stored in `live_news_items` (duplicate detection + self-exclusion)
        existing_article_id: Optional[str] = None
        existing_row: Optional[Dict[str, Any]] = None
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT id, title, summary, publisher, source_url, published_at, retrieved_at, language FROM live_news_items ORDER BY retrieved_at DESC LIMIT 400"
            ).fetchall()
            for r in rows:
                rd = dict(r)
                if rd.get("source_url") and canonical_url(rd["source_url"]) == norm_canon:
                    existing_article_id = rd["id"]
                    existing_row = rd
                    break

        # 3. Respect robots.txt
        robots_ok, robots_reason = self._check_robots_allowed(cleaned_url)
        if not robots_ok and not manual_fallback_text:
            return self._build_unified_investigation(
                input_type="url",
                title=f"URL Blocked by robots.txt: {domain}",
                original_input=cleaned_url,
                source_url=cleaned_url,
                requested_language=language,
                db_result=None,
                url_analysis={
                    "url_access_status": "robots_disallowed",
                    "domain": domain,
                    "parent_organization": org_meta["parent_org"],
                    "robots_allowed": False,
                    "reason": robots_reason,
                    "manual_fallback_guidance": "TruthLens respects robots.txt and will not bypass site policies. Copy the relevant claim text into the Text tab or paste it into the manual fallback box below.",
                    "already_in_database": bool(existing_article_id),
                    "existing_article_id": existing_article_id,
                },
                extra_limitations=[robots_reason or "URL blocked by robots.txt policy."],
                investigation_status="url_access_blocked",
                user_id=user_id,
                persist_history=False,
            )

        # 4. Safe fetch with per-hop redirect SSRF validation (or use manual_fallback_text / existing DB copy)
        extracted_title = domain
        extracted_text = ""
        published_at = None
        final_url = cleaned_url
        http_status: Optional[int] = None
        url_access_status = "ok"
        access_reason: Optional[str] = None
        content_type = ""

        if manual_fallback_text and manual_fallback_text.strip():
            extracted_text = multilingual_service.normalize_text(manual_fallback_text)
            extracted_title = f"Manual Text for {domain}"
            url_access_status = "manual_fallback_supplied"
        else:
            try:
                resp = safe_http_get(
                    cleaned_url,
                    timeout=10.0,
                    max_redirects=3,
                    headers={"User-Agent": "TruthLens-Verifier/2.8 (+https://truthlens.local)"},
                )
                http_status = resp.status_code
                final_url = str(resp.url)
                content_type = (resp.headers.get("content-type") or "").lower()

                if http_status in (401, 402, 403):
                    url_access_status = "paywalled_or_forbidden"
                    access_reason = f"Publisher returned HTTP {http_status} (access restricted or paywalled). TruthLens does not bypass paywalls or authentication."
                elif http_status == 429:
                    url_access_status = "rate_limited"
                    access_reason = "Publisher rate-limited automated requests (HTTP 429)."
                elif http_status >= 400:
                    url_access_status = "http_error"
                    access_reason = f"Publisher returned HTTP {http_status}."
                elif content_type.startswith("video/"):
                    # Direct public video URL -> stream bounded bytes to temp file & delegate to verify_video!
                    max_b = min(25 * 1024 * 1024, settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024)
                    raw_bytes = resp.content
                    if len(raw_bytes) > max_b:
                        raise HTTPException(status_code=413, detail="Remote video exceeds maximum allowed size.")
                    ext = ".mp4" if "mp4" in content_type else ".webm"
                    with tempfile.TemporaryDirectory(prefix="tl_url_vid_") as td:
                        vp = Path(td) / f"remote_clip{ext}"
                        vp.write_bytes(raw_bytes)
                        fmeta = {
                            "original_filename": Path(urlparse(final_url).path).name or f"remote_clip{ext}",
                            "stored_filename": vp.name,
                            "mime_type": content_type.split(";")[0],
                            "size_bytes": len(raw_bytes),
                            "sha256": hashlib.sha256(raw_bytes).hexdigest(),
                        }
                        return self.verify_video(
                            video_path=vp,
                            file_meta=fmeta,
                            source_url=final_url,
                            language=language,
                            user_id=user_id,
                            persist_history=persist_history,
                        )
                else:
                    parsed_art = self._extract_article_from_html(resp.text, final_url)
                    extracted_title = parsed_art["title"]
                    extracted_text = parsed_art["extracted_text"]
                    published_at = parsed_art["published_at"]
                    if parsed_art["paywall_detected"]:
                        url_access_status = "paywalled_or_forbidden"
                        access_reason = "Page appears paywalled or subscriber-only; TruthLens does not bypass paywalls."
                    elif len(extracted_text) < 40:
                        url_access_status = "extraction_insufficient"
                        access_reason = "Page returned very little readable article text (possibly JavaScript-only or restricted)."
            except HTTPException:
                raise
            except Exception as exc:
                url_access_status = "unreachable"
                access_reason = f"Could not reach URL ({type(exc).__name__})."

        # If live fetch failed but article is ALREADY in our DB, transparently note & verify stored text!
        if url_access_status != "ok" and url_access_status != "manual_fallback_supplied":
            if existing_row:
                extracted_title = existing_row["title"]
                extracted_text = f"{existing_row['title']}. {existing_row.get('summary') or ''}".strip()
                published_at = existing_row.get("published_at")
                url_access_status = "loaded_from_existing_database_copy"
            else:
                return self._build_unified_investigation(
                    input_type="url",
                    title=f"URL Unavailable: {domain}",
                    original_input=cleaned_url,
                    source_url=cleaned_url,
                    requested_language=language,
                    db_result=None,
                    url_analysis={
                        "url_access_status": url_access_status,
                        "http_status": http_status,
                        "domain": domain,
                        "parent_organization": org_meta["parent_org"],
                        "robots_allowed": True,
                        "reason": access_reason,
                        "manual_fallback_guidance": (
                            "Could not retrieve article text from this URL. Paste the relevant excerpt "
                            "into the Manual Fallback box below or switch to the Text tab to verify its claims."
                        ),
                        "already_in_database": False,
                    },
                    extra_limitations=[access_reason or "URL could not be retrieved."],
                    investigation_status="url_access_blocked",
                    user_id=user_id,
                    persist_history=False,
                )

        # 5. Run STRICT DB-ONLY verification excluding self-URL / existing_article_id!
        db_res = self.db_verifier.verify_claims_against_database(
            title=extracted_title,
            content_text=extracted_text,
            source_url=final_url,
            language=language,
            publisher=org_meta["parent_org"] if org_meta["parent_org"] != domain else domain,
            published_at=published_at,
            exclude_article_id=existing_article_id,
        )

        url_analysis = {
            "url_access_status": url_access_status,
            "http_status": http_status,
            "submitted_url": cleaned_url,
            "final_url": final_url,
            "canonical_url": canonical_url(final_url),
            "domain": domain,
            "parent_organization": org_meta["parent_org"],
            "org_type": org_meta["org_type"],
            "extracted_title": extracted_title,
            "published_at": published_at,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "extracted_char_count": len(extracted_text),
            "extracted_excerpt": extracted_text[:500],
            "robots_allowed": robots_ok,
            "already_in_database": bool(existing_article_id),
            "existing_article_id": existing_article_id,
            "self_article_excluded": True,
            "reason": access_reason,
        }

        return self._build_unified_investigation(
            input_type="url",
            title=extracted_title,
            original_input=extracted_text,
            source_url=final_url,
            requested_language=language,
            db_result=db_res,
            url_analysis=url_analysis,
            user_id=user_id,
            persist_history=persist_history,
        )


multimodal_verification_service = MultimodalVerificationService()
