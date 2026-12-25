"""
TruthLens 2.5 Flagship Feature: Community Signal (Parts 6, 7 & 10)
------------------------------------------------------------------
Anonymous Event Reporting, Privacy-Segregated Evidence Storage & Future News Matching.

CORE SECURITY & INTEGRITY GUARANTEES:
  1. Never requires submitter identity, email, or phone number.
  2. Generates unpredictable random public IDs (`CS-<12 hex>`) and hashed receipt tokens;
     never exposes internal row IDs or storage paths.
  3. Separates sensitive optional metadata (`community_report_private_meta`: exact location,
     optional contact, observations) from public records (`community_reports`).
  4. Strips EXIF & GPS metadata from uploaded photos into redacted copies while preserving
     originals strictly in a restricted folder. Rejects executables, scripts, path traversal,
     and magic-byte mismatches.
  5. Every report starts as `UNVERIFIED_COMMUNITY_REPORT`. Unverified reports are NEVER
     public by default and NEVER used as confirmed evidence in news verification verdicts.
  6. Multi-factor future news matching (`COMMUNITY_REPORT_TO_NEWS_MATCH`) distinguishes
     event occurrence time, submission time, and article publication time — answering whether
     the report preceded available database news ONLY when stored timestamps support it,
     and NEVER claiming the submitter predicted an event or auto-confirming a report without review.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

from ..core.config import settings
from ..db.database import TruthLensDatabase, db
from .article_provenance_utils import (
    article_canonical_entities,
    jaccard,
    parse_iso_dt,
    parse_quantity,
    shingles,
    substantive_tokens,
)
from .claim_service import claim_service
from .live_event_bus import live_event_bus
from .malware_scanner_service import malware_scanner_service
from .multilingual_service import multilingual_service

COMMUNITY_STATUSES = (
    "UNVERIFIED_COMMUNITY_REPORT",
    "RECEIVED",
    "UNDER_REVIEW",
    "NEEDS_MORE_INFORMATION",
    "POTENTIAL_NEWS_MATCH",
    "PARTIALLY_CORROBORATED",
    "INDEPENDENTLY_CORROBORATED",
    "UNRESOLVED",
    "REJECTED",
    "EXPIRED",
)

ALLOWED_CATEGORIES = (
    "Public Safety",
    "Infrastructure & Civic",
    "Weather & Disaster",
    "Health & Environment",
    "Transport & Mobility",
    "Governance & Policy",
    "Regional Event",
    "Other",
)

ALLOWED_UPLOAD_SPECS = {
    ".jpg": ("image", "image/jpeg", (b"\xff\xd8\xff",)),
    ".jpeg": ("image", "image/jpeg", (b"\xff\xd8\xff",)),
    ".png": ("image", "image/png", (b"\x89PNG\r\n\x1a\n",)),
    ".webp": ("image", "image/webp", (b"RIFF",)),
    ".pdf": ("document", "application/pdf", (b"%PDF-",)),
    ".mp4": ("video", "video/mp4", (b"ftyp",)),
    ".webm": ("video", "video/webm", (b"\x1a\x45\xdf\xa3",)),
}
FORBIDDEN_EXTENSIONS = {
    ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".js", ".mjs", ".vbs",
    ".html", ".htm", ".svg", ".php", ".py", ".msi", ".scr", ".com", ".jar",
}
MAX_COMMUNITY_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB

ANONYMITY_LIMITATIONS_NOTICE = (
    "TruthLens does not ask for your name, account, or IP address to submit a community report, and strips EXIF/GPS "
    "metadata from public-facing photo copies. However, absolute anonymity cannot be guaranteed: hosting/network logs "
    "or identifying details inside uploaded media or text could still reveal identity. Avoid uploading faces, license "
    "plates, or personal details you do not wish to share with authorized reviewers."
)

# Abuse / PII / defamation screening patterns (flags for reviewer moderation; never auto-publishes!)
_PHONE_RE = re.compile(r"\b(?:\+?\d[\d\s-]{8,14}\d)\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_DOXX_OR_THREAT_CUES = (
    "home address", "phone number", "kill ", "murder ", "attack his", "attack her",
    "leak his", "leak her", "doxx", "bomb ", "how to make a weapon", "harass ",
)


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _safe_filename(name: str) -> str:
    # Reject traversal segments and strip unsafe characters
    base = Path(name or "attachment").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:100] or "attachment"


def _screen_text_for_abuse_and_pii(title: str, description: str) -> Tuple[List[str], str]:
    combined = f"{title} {description}"
    low = combined.lower()
    flags: List[str] = []
    if _PHONE_RE.search(combined) or _EMAIL_RE.search(combined):
        flags.append("possible_personal_contact_or_doxxing")
    if any(c in low for c in _DOXX_OR_THREAT_CUES):
        flags.append("possible_threat_harassment_or_doxxing")
    # Flag named-person allegation cues so reviewer checks defamation risk before any public summary
    ents = claim_service.extract_entities(combined)
    if ents.get("people") and any(w in low for w in ("bribe", "corrupt", "criminal", "fraud", "guilty", "stole", "accused")):
        flags.append("personal_allegation_requires_reviewer_check")

    # Produce redacted public summary (strips phone numbers and emails automatically)
    redacted = _PHONE_RE.sub("[REDACTED_PHONE]", description)
    redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", redacted)
    redacted_summary = multilingual_service.normalize_text(redacted)[:260]
    return flags, redacted_summary


_SPAM_PHRASES = (
    "buy now", "free bitcoin", "crypto giveaway", "click this link",
    "earn money fast", "online casino", "limited time offer", "whatsapp me at",
)
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


def _screen_spam(title: str, description: str) -> List[str]:
    combined = f"{title} {description}".strip()
    low = combined.lower()
    flags: List[str] = []
    if any(p in low for p in _SPAM_PHRASES):
        flags.append("commercial_or_promotional_spam_pattern")
    urls = _URL_RE.findall(combined)
    if len(urls) >= 3:
        flags.append("excessive_external_links")
    words = [w for w in re.findall(r"[a-z0-9\u0C80-\u0CFF]+", low) if len(w) >= 2]
    if len(words) >= 12 and (len(set(words)) / len(words)) < 0.32:
        flags.append("repetitive_spam_text")
    if re.search(r"(.)\1{9,}", combined):
        flags.append("repeated_character_spam")
    return flags


def _compute_content_fingerprint(title: str, description: str, approx_loc: str) -> str:
    norm = re.sub(r"\s+", " ", f"{title} {description} {approx_loc}".lower()).strip()
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


class CommunitySignalService:
    """TruthLens Community Signal — Anonymous Submissions, Privacy Governance, Malware Quarantine & Future News Matching."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db
        self._quarantine_dir = settings.COMMUNITY_UPLOAD_DIR / "quarantine"
        self._restricted_dir = settings.COMMUNITY_UPLOAD_DIR / "restricted_originals"
        self._redacted_dir = settings.COMMUNITY_UPLOAD_DIR / "redacted_previews"
        self._quarantine_dir.mkdir(parents=True, exist_ok=True)
        self._restricted_dir.mkdir(parents=True, exist_ok=True)
        self._redacted_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. Quarantine-First Attachment Validation, ClamAV Scan & EXIF Stripping
    # ------------------------------------------------------------------
    def _validate_and_store_attachment(
        self,
        report_id: str,
        filename: str,
        content_bytes: bytes,
        scanner: Optional[Any] = None,
    ) -> Dict[str, Any]:
        if not filename or ".." in filename or "/" in filename or "\\" in filename:
            raise ValueError("Invalid filename (path traversal or directory separators are rejected).")
        if not content_bytes:
            raise ValueError("Uploaded file is empty.")
        if len(content_bytes) > MAX_COMMUNITY_UPLOAD_BYTES:
            raise ValueError(f"Uploaded file exceeds maximum allowed size ({MAX_COMMUNITY_UPLOAD_BYTES // (1024 * 1024)} MB).")

        ext = Path(filename).suffix.lower()
        if ext in FORBIDDEN_EXTENSIONS or ext not in ALLOWED_UPLOAD_SPECS:
            raise ValueError(f"Unsupported or potentially unsafe file extension '{ext}'. Allowed: JPG, PNG, WEBP, PDF, MP4, WEBM.")

        media_type, mime_type, magic_sigs = ALLOWED_UPLOAD_SPECS[ext]
        head = content_bytes[:32]
        if ext == ".mp4":
            valid_magic = b"ftyp" in head[:16]
        else:
            valid_magic = any(head.startswith(sig) for sig in magic_sigs)
        # Always run EICAR/malware scan BEFORE rejecting or accepting so EICAR inside any wrapper is explicitly flagged!
        sha = hashlib.sha256(content_bytes).hexdigest()
        att_id = f"CATT-{secrets.token_hex(6).upper()}"
        safe_name = _safe_filename(filename)

        # Step 1: Stage raw upload strictly inside quarantine directory first!
        quarantine_path = (self._quarantine_dir / f"{att_id}_{safe_name}").resolve()
        if self._quarantine_dir.resolve() not in quarantine_path.parents:
            raise ValueError("Unsafe quarantine path rejected.")
        quarantine_path.write_bytes(content_bytes)

        # Step 2: Malware scan (embedded EICAR/PE/ELF pre-screen + optional ClamAV clamd/clamscan)
        active_scanner = scanner or malware_scanner_service
        scan_result = active_scanner.scan_quarantined_file(quarantine_path, content_bytes)
        if scan_result.get("infected"):
            quarantine_path.unlink(missing_ok=True)
            self.db.log_audit(
                "community_attachment_malware_rejected",
                "community_attachment",
                resource_id=att_id,
                details={
                    "report_id": report_id,
                    "signature": scan_result.get("signature"),
                    "scanner_engine": scan_result.get("scanner_engine"),
                    "sha256_hash": sha,
                },
            )
            raise ValueError(
                f"Malware or unsafe payload detected ({scan_result.get('signature')}); upload rejected and deleted from quarantine."
            )

        if not valid_magic:
            quarantine_path.unlink(missing_ok=True)
            raise ValueError(f"File signature (magic bytes) does not match claimed format '{ext}'.")

        # Validate image decode integrity even if scanner is unavailable so corrupted/malformed images are always rejected
        decoded_clean_jpeg: Optional[bytes] = None
        if media_type == "image":
            try:
                with Image.open(io.BytesIO(content_bytes)) as img:
                    img.load()
                    rgb = img.convert("RGB")
                    clean_buf = io.BytesIO()
                    rgb.save(clean_buf, format="JPEG", quality=88)
                    decoded_clean_jpeg = clean_buf.getvalue()
            except Exception as exc:
                quarantine_path.unlink(missing_ok=True)
                raise ValueError(f"Corrupted or unreadable image file: {type(exc).__name__}")

        # Step 3: Release from quarantine ONLY if ClamAV genuinely confirmed `clean_clamav`!
        is_quarantined = bool(scan_result.get("quarantined", True))
        scan_status = scan_result.get("scan_status", "quarantined_scanner_unavailable")
        orig_path: Path
        redacted_path: Optional[Path] = None
        exif_stripped = False

        if not is_quarantined and scan_status == "clean_clamav":
            orig_path = (self._restricted_dir / f"{att_id}_{safe_name}").resolve()
            if self._restricted_dir.resolve() not in orig_path.parents:
                quarantine_path.unlink(missing_ok=True)
                raise ValueError("Unsafe storage path rejected.")
            quarantine_path.replace(orig_path)
            if decoded_clean_jpeg is not None:
                redacted_path = (self._redacted_dir / f"{att_id}_redacted.jpg").resolve()
                redacted_path.write_bytes(decoded_clean_jpeg)
                exif_stripped = True
            stored_quarantine_path = None
        else:
            # SAFE UNAVAILABLE-SCANNER POLICY:
            # Keep file strictly inside quarantine/, NEVER mark clean, NEVER expose public preview!
            orig_path = quarantine_path
            stored_quarantine_path = str(quarantine_path)
            redacted_path = None
            exif_stripped = False

        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO community_attachments (
                    id, report_id, original_filename_safe, media_type, mime_type,
                    size_bytes, sha256_hash, restricted_storage_path, redacted_storage_path,
                    exif_stripped, scan_status, created_at,
                    quarantine_storage_path, is_quarantined, scanner_engine, scanned_at, scanner_error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    att_id,
                    report_id,
                    safe_name,
                    media_type,
                    mime_type,
                    len(content_bytes),
                    sha,
                    str(orig_path),
                    str(redacted_path) if redacted_path else None,
                    1 if exif_stripped else 0,
                    scan_status,
                    now_iso,
                    stored_quarantine_path,
                    1 if is_quarantined else 0,
                    scan_result.get("scanner_engine"),
                    scan_result.get("scanned_at"),
                    scan_result.get("scanner_error"),
                ),
            )
        return {
            "id": att_id,
            "filename": safe_name,
            "media_type": media_type,
            "mime_type": mime_type,
            "size_bytes": len(content_bytes),
            "sha256_hash": sha,
            "exif_stripped": exif_stripped,
            "is_quarantined": is_quarantined,
            "scan_status": scan_status,
            "scanner_engine": scan_result.get("scanner_engine"),
            "scanned_at": scan_result.get("scanned_at"),
            "scanner_error": scan_result.get("scanner_error"),
            "public_preview_blocked": is_quarantined,
        }

    # ------------------------------------------------------------------
    # 2. Anonymous Report Submission (View 1: PUBLIC SUBMISSION FORM)
    # ------------------------------------------------------------------
    def submit_report(
        self,
        title: str,
        description: str,
        category: str = "Regional Event",
        approximate_location: str = "",
        event_occurred_at: Optional[str] = None,
        language: str = "auto",
        protected_exact_location: Optional[str] = None,
        location_consent: bool = False,
        optional_contact: Optional[str] = None,
        additional_observations: Optional[str] = None,
        attachments: Optional[List[Tuple[str, bytes]]] = None,
        scanner: Optional[Any] = None,
    ) -> Dict[str, Any]:
        title_clean = multilingual_service.normalize_text(title)
        desc_clean = multilingual_service.normalize_text(description)
        approx_loc = multilingual_service.normalize_text(approximate_location) or "Unspecified area"
        if len(title_clean) < 4 or len(desc_clean) < 10:
            raise ValueError("Please provide a descriptive event title (>=4 chars) and description (>=10 chars).")

        cat = category if category in ALLOWED_CATEGORIES else "Other"
        det_lang = multilingual_service.detect_language(f"{title_clean} {desc_clean}")
        lang_code = det_lang["code"] if language in ("auto", "", None) else language.lower()

        now = datetime.now(timezone.utc)
        submitted_at = now.isoformat()
        retention_exp = (now + timedelta(days=settings.COMMUNITY_RETENTION_DAYS)).isoformat()

        # Unpredictable random public report ID + private receipt token
        public_report_id = f"CS-{secrets.token_hex(6).upper()}"
        receipt_token = secrets.token_urlsafe(18)

        abuse_flags, redacted_summary = _screen_text_for_abuse_and_pii(title_clean, desc_clean)
        spam_flags = _screen_spam(title_clean, desc_clean)
        fingerprint = _compute_content_fingerprint(title_clean, desc_clean, approx_loc)
        norm_search = multilingual_service.normalize_text(f"{title_clean} {desc_clean} {approx_loc} {cat}")

        # Duplicate / near-duplicate report detection (links duplicates cleanly without discarding distinct witness accounts)
        duplicate_of_id: Optional[str] = None
        new_shingles = shingles(f"{title_clean} {desc_clean}", 4)
        with self.db.connection() as conn:
            exact_dup = conn.execute(
                """
                SELECT public_report_id FROM community_reports
                WHERE is_deleted = 0 AND content_fingerprint = ?
                ORDER BY submitted_at ASC LIMIT 1
                """,
                (fingerprint,),
            ).fetchone()
            if exact_dup:
                duplicate_of_id = exact_dup["public_report_id"]
                spam_flags.append("duplicate_exact_submission")
            else:
                recent_rows = conn.execute(
                    """
                    SELECT public_report_id, title, description, approximate_location
                    FROM community_reports
                    WHERE is_deleted = 0 AND status NOT IN ('REJECTED', 'EXPIRED')
                    ORDER BY submitted_at DESC LIMIT 80
                    """
                ).fetchall()
                for rr in recent_rows:
                    cand_sh = shingles(f"{rr['title']} {rr['description']}", 4)
                    if len(new_shingles) >= 5 and jaccard(new_shingles, cand_sh) >= 0.72:
                        duplicate_of_id = rr["public_report_id"]
                        spam_flags.append("possible_near_duplicate_submission")
                        break

            conn.execute(
                """
                INSERT INTO community_reports (
                    public_report_id, title, description, category, language,
                    normalized_search_text, approximate_location, event_occurred_at,
                    submitted_at, status, public_summary_redacted, is_public_summary_approved,
                    abuse_flags_json, retention_expires_at, is_deleted, updated_at,
                    content_fingerprint, duplicate_of_report_id, spam_flags_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, 0, ?, ?, ?, ?)
                """,
                (
                    public_report_id,
                    title_clean,
                    desc_clean,
                    cat,
                    lang_code,
                    norm_search,
                    approx_loc,
                    event_occurred_at.strip() if event_occurred_at else None,
                    submitted_at,
                    "UNVERIFIED_COMMUNITY_REPORT",
                    redacted_summary,
                    json.dumps(abuse_flags, ensure_ascii=False),
                    retention_exp,
                    submitted_at,
                    fingerprint,
                    duplicate_of_id,
                    json.dumps(spam_flags, ensure_ascii=False),
                ),
            )
            conn.execute(
                """
                INSERT INTO community_report_private_meta (
                    report_id, protected_exact_location, optional_contact,
                    additional_observations, location_consent, receipt_token_hash, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    public_report_id,
                    (protected_exact_location.strip() if (protected_exact_location and location_consent) else None),
                    (optional_contact.strip()[:200] if optional_contact else None),
                    (additional_observations.strip()[:2000] if additional_observations else None),
                    1 if location_consent else 0,
                    _hash_token(receipt_token),
                    submitted_at,
                ),
            )

        stored_attachments: List[Dict[str, Any]] = []
        try:
            for fname, data in (attachments or []):
                stored_attachments.append(
                    self._validate_and_store_attachment(public_report_id, fname, data, scanner=scanner)
                )
        except Exception:
            # Roll back report cleanly if attachment validation or malware scan fails so partial corrupt records never persist
            with self.db.connection() as conn:
                self._delete_report_files_and_rows(conn, public_report_id)
            raise

        # Immediately check against existing stored news articles (never discarding if 0 matches!)
        initial_matches = self.match_report_against_existing_news(public_report_id)
        current_status = "POTENTIAL_NEWS_MATCH" if initial_matches else "UNVERIFIED_COMMUNITY_REPORT"

        # Publish privacy-safe live notifications (NEVER include private contact/exact location!)
        live_event_bus.publish(
            "community_report_received",
            {
                "public_report_id": public_report_id,
                "category": cat,
                "language": lang_code,
                "approximate_location": approx_loc,
                "status": current_status,
                "submitted_at": submitted_at,
                "initial_matches_found": len(initial_matches),
                "duplicate_of_report_id": duplicate_of_id,
                "spam_flags": spam_flags,
            },
            scope="reviewer",
        )
        # Public aggregate counter event (no raw content or sensitive details)
        live_event_bus.publish(
            "community_activity_notice",
            {"category": cat, "language": lang_code, "submitted_at": submitted_at, "status": current_status},
            scope="public",
        )
        self.db.log_audit(
            "community_report_submitted",
            "community_report",
            resource_id=public_report_id,
            details={
                "category": cat,
                "language": lang_code,
                "attachments": len(stored_attachments),
                "abuse_flags": abuse_flags,
                "spam_flags": spam_flags,
                "duplicate_of_report_id": duplicate_of_id,
            },
        )

        return {
            "public_report_id": public_report_id,
            "receipt_token": receipt_token,
            "status": current_status,
            "submitted_at": submitted_at,
            "event_occurred_at": event_occurred_at,
            "approximate_location": approx_loc,
            "language": lang_code,
            "category": cat,
            "duplicate_detected": duplicate_of_id is not None,
            "duplicate_of_report_id": duplicate_of_id,
            "spam_flags": spam_flags,
            "attachments": stored_attachments,
            "initial_potential_news_matches": len(initial_matches),
            "retention_expires_at": retention_exp,
            "privacy_notice": ANONYMITY_LIMITATIONS_NOTICE,
            "status_note": (
                "Your report has been stored separately as an unverified community observation and will automatically "
                "be checked against newly ingested news articles. Save your Public Report ID and Receipt Token to check status or request deletion."
            ),
        }

    # ------------------------------------------------------------------
    # 3. Multi-Factor Future News Matching Engine (Parts 6.5, 6.6 & 7)
    # ------------------------------------------------------------------
    def _evaluate_report_article_match(
        self,
        report: Dict[str, Any],
        article: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """
        Multi-factor match between a community report and a stored news article.
        Uses entities + location + date proximity + category + numbers + cross-lingual tokens.
        NEVER matches on single generic keywords; NEVER invents probability scores.
        """
        rep_text = f"{report['title']} {report['description']} {report['approximate_location']}"
        art_text = f"{article['title']} {article.get('summary') or ''}"

        r_ents_dict = claim_service.extract_entities(rep_text)
        a_ents_dict = claim_service.extract_entities(art_text)

        r_canon = article_canonical_entities({"title": report["title"], "raw_text": rep_text, "entities": r_ents_dict})
        a_canon = article_canonical_entities({"title": article["title"], "raw_text": art_text, "entities": a_ents_dict})
        shared_ents = sorted(r_canon & a_canon)

        # Location similarity
        r_loc_toks = substantive_tokens(report.get("approximate_location") or "")
        a_loc_toks = substantive_tokens(art_text)
        shared_loc = sorted(r_loc_toks & a_loc_toks)
        r_spec_locs = {l.lower() for l in (r_ents_dict.get("locations") or []) if l.lower() not in ("india", "ಭಾರತ")}
        a_spec_locs = {l.lower() for l in (a_ents_dict.get("locations") or []) if l.lower() not in ("india", "ಭಾರತ")}
        # Explicit conflicting location guard (e.g. Bengaluru vs Wayanad)
        if r_spec_locs and a_spec_locs and not (r_spec_locs & a_spec_locs):
            return None

        # Cross-lingual substantive token overlap
        r_toks = substantive_tokens(rep_text)
        a_toks = substantive_tokens(art_text)
        shared_toks = sorted(r_toks & a_toks)
        tok_jacc = jaccard(r_toks, a_toks)

        # Numerical details
        r_qty = parse_quantity(rep_text)
        a_qty = parse_quantity(art_text)
        num_match = False
        num_diff_note = None
        if r_qty and a_qty and r_qty["dimension"] == a_qty["dimension"]:
            rel_diff = abs(r_qty["normalized_value"] - a_qty["normalized_value"]) / max(1.0, max(abs(r_qty["normalized_value"]), abs(a_qty["normalized_value"])))
            if rel_diff <= 0.05:
                num_match = True
            else:
                num_diff_note = f"Report mentions {r_qty['raw_match']}, whereas published article cites {a_qty['raw_match']}."

        # Date / time proximity + hard wrong-date guard (>30 days apart cannot match same breaking event!)
        occ_dt_check = parse_iso_dt(report.get("event_occurred_at"))
        ref_dt = occ_dt_check or parse_iso_dt(report.get("submitted_at"))
        art_dt = parse_iso_dt(article.get("published_at")) or parse_iso_dt(article.get("retrieved_at"))
        time_close = False
        days_delta: Optional[float] = None
        if ref_dt and art_dt:
            days_delta = round((art_dt - ref_dt).total_seconds() / 86400.0, 2)
            if occ_dt_check and abs(days_delta) > 30.0:
                return None
            if abs(days_delta) <= 14.0:
                time_close = True

        # Non-location substantive token overlap (prevents two unrelated incidents in the same city colliding!)
        non_loc_shared = [t for t in shared_toks if t not in r_loc_toks and t not in r_spec_locs and t not in a_spec_locs]

        # Multi-factor qualification gate (requires >=2 distinct signal families; NEVER single keyword!)
        factors: List[str] = []
        if shared_ents:
            factors.append(f"entity_match:{','.join(shared_ents[:4])}")
        if shared_loc:
            factors.append(f"location_match:{','.join(shared_loc[:3])}")
        if len(non_loc_shared) >= 2 and tok_jacc >= 0.12:
            factors.append(f"semantic_lexical_overlap:{len(non_loc_shared)}_terms")
        if num_match:
            factors.append(f"numerical_match:{r_qty['raw_match']}")
        if time_close:
            factors.append(f"temporal_proximity:{days_delta}_days")

        strong_content_overlap = (
            (len(non_loc_shared) >= 2 and (len(shared_ents) >= 1 or len(shared_loc) >= 1))
            or (len(shared_ents) >= 2 and len(non_loc_shared) >= 1)
            or (len(shared_loc) >= 1 and len(non_loc_shared) >= 1 and num_match)
            or (report["language"] != article.get("language") and len(shared_ents) >= 1 and len(non_loc_shared) >= 1)
        )
        if not strong_content_overlap or len(factors) < 2:
            return None

        # Honest early-signal temporal analysis (Part 6.6)
        sub_dt = parse_iso_dt(report.get("submitted_at"))
        pub_dt = parse_iso_dt(article.get("published_at"))
        occ_dt = parse_iso_dt(report.get("event_occurred_at"))
        if sub_dt and pub_dt:
            reported_before = sub_dt < pub_dt
            if reported_before:
                lead_hours = round((pub_dt - sub_dt).total_seconds() / 3600.0, 2)
                temporal_summary = (
                    f"Community report was submitted at {report['submitted_at']}, approximately {lead_hours} hour(s) "
                    f"BEFORE the stored article's publication timestamp ({article['published_at']}). "
                    "This reflects timestamp precedence relative to the available TruthLens database only and does NOT imply prediction."
                )
            else:
                lag_hours = round((sub_dt - pub_dt).total_seconds() / 3600.0, 2)
                temporal_summary = (
                    f"Community report was submitted at {report['submitted_at']}, approximately {lag_hours} hour(s) "
                    f"AFTER the stored article's publication timestamp ({article['published_at']})."
                )
        else:
            reported_before = None
            temporal_summary = (
                "Article original publication timestamp is unavailable; cannot establish whether the community report "
                "preceded publication."
            )

        differences: List[str] = []
        if num_diff_note:
            differences.append(num_diff_note)
        if report["language"] != article.get("language"):
            differences.append(f"Cross-lingual match: community report in {report['language'].upper()} vs published article in {str(article.get('language') or 'en').upper()}.")
        if occ_dt and pub_dt:
            differences.append(f"Reported event occurrence time ({report['event_occurred_at']}) vs submission time ({report['submitted_at']}) vs article publication ({article['published_at']}).")

        return {
            "report_id": report["public_report_id"],
            "article_id": article["id"],
            "relationship_type": "COMMUNITY_REPORT_TO_NEWS_MATCH",
            "matching_factors": factors,
            "matching_evidence": {
                "shared_entities": shared_ents[:6],
                "shared_location_terms": shared_loc[:4],
                "shared_substantive_tokens": shared_toks[:8],
                "article_title": article["title"],
                "article_publisher": article["publisher"],
                "article_url": article["source_url"],
                "article_published_at": article.get("published_at"),
            },
            "differences": differences,
            "reported_before_article_published": reported_before,
            "temporal_summary": temporal_summary,
        }

    def _persist_match(self, match: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        now_iso = datetime.now(timezone.utc).isoformat()
        match_id = f"CMAT-{uuid.uuid4().hex[:10].upper()}"
        with self.db.connection() as conn:
            existing = conn.execute(
                "SELECT id FROM community_news_matches WHERE report_id = ? AND article_id = ?",
                (match["report_id"], match["article_id"]),
            ).fetchone()
            if existing:
                return None
            conn.execute(
                """
                INSERT INTO community_news_matches (
                    id, report_id, article_id, relationship_type,
                    matching_factors_json, matching_evidence_json, differences_json,
                    reported_before_article_published, temporal_summary,
                    review_status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_review', ?, ?)
                """,
                (
                    match_id,
                    match["report_id"],
                    match["article_id"],
                    match["relationship_type"],
                    json.dumps(match["matching_factors"], ensure_ascii=False),
                    json.dumps(match["matching_evidence"], ensure_ascii=False),
                    json.dumps(match["differences"], ensure_ascii=False),
                    (1 if match["reported_before_article_published"] is True else (0 if match["reported_before_article_published"] is False else None)),
                    match["temporal_summary"],
                    now_iso,
                    now_iso,
                ),
            )
            # Update report status at most to POTENTIAL_NEWS_MATCH (NEVER auto-confirm!)
            conn.execute(
                """
                UPDATE community_reports
                SET status = CASE
                    WHEN status IN ('UNVERIFIED_COMMUNITY_REPORT', 'RECEIVED', 'UNRESOLVED') THEN 'POTENTIAL_NEWS_MATCH'
                    ELSE status
                END,
                updated_at = ?
                WHERE public_report_id = ?
                """,
                (now_iso, match["report_id"]),
            )

        saved = {**match, "id": match_id, "review_status": "pending_review", "created_at": now_iso}
        live_event_bus.publish(
            "community_match_discovered",
            {
                "match_id": match_id,
                "report_id": match["report_id"],
                "article_id": match["article_id"],
                "article_publisher": match["matching_evidence"]["article_publisher"],
                "article_title": match["matching_evidence"]["article_title"],
                "reported_before_article_published": match["reported_before_article_published"],
                "created_at": now_iso,
            },
            scope="reviewer",
        )
        return saved

    def match_report_against_existing_news(self, public_report_id: str) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            r_row = conn.execute(
                "SELECT * FROM community_reports WHERE public_report_id = ? AND is_deleted = 0",
                (public_report_id,),
            ).fetchone()
            if not r_row:
                return []
            report = dict(r_row)
            news_rows = conn.execute(
                "SELECT * FROM live_news_items ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT 250"
            ).fetchall()

        created: List[Dict[str, Any]] = []
        for nr in news_rows:
            cand = self._evaluate_report_article_match(report, dict(nr))
            if cand:
                persisted = self._persist_match(cand)
                if persisted:
                    created.append(persisted)
        return created

    def match_article_against_community_reports(self, article_id: str) -> List[Dict[str, Any]]:
        """Called automatically when a newly ingested article enters Live News (Part 7 delayed matching)."""
        with self.db.connection() as conn:
            a_row = conn.execute("SELECT * FROM live_news_items WHERE id = ?", (article_id,)).fetchone()
            if not a_row:
                return []
            article = dict(a_row)
            rep_rows = conn.execute(
                """
                SELECT * FROM community_reports
                WHERE is_deleted = 0 AND status NOT IN ('REJECTED', 'EXPIRED')
                ORDER BY submitted_at DESC
                LIMIT 300
                """
            ).fetchall()

        created: List[Dict[str, Any]] = []
        for rr in rep_rows:
            cand = self._evaluate_report_article_match(dict(rr), article)
            if cand:
                persisted = self._persist_match(cand)
                if persisted:
                    created.append(persisted)
        return created

    # ------------------------------------------------------------------
    # 4. Separate Privacy-Enforced Views (Views 2, 3 & 4)
    # ------------------------------------------------------------------
    def get_public_receipt_status(self, public_report_id: str) -> Optional[Dict[str, Any]]:
        """View 2: Safe submitter receipt check — NEVER returns private metadata, exact location, or contact."""
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT public_report_id, category, language, approximate_location,
                       event_occurred_at, submitted_at, status, retention_expires_at, updated_at
                FROM community_reports
                WHERE public_report_id = ? AND is_deleted = 0
                """,
                (public_report_id,),
            ).fetchone()
            if not row:
                return None
            m_cnt = conn.execute(
                "SELECT COUNT(*) AS c FROM community_news_matches WHERE report_id = ?",
                (public_report_id,),
            ).fetchone()["c"]
        d = dict(row)
        d["potential_news_matches_count"] = int(m_cnt)
        d["privacy_note"] = "Sensitive details, exact location, contact info, and raw attachments are withheld from public status lookups."
        return d

    def list_redacted_public_summaries(self, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        """View 3: Redacted public summaries ONLY for reviewer-approved corroborated items (zero raw unverified allegations)."""
        page = max(1, page)
        page_size = max(1, min(50, page_size))
        offset = (page - 1) * page_size
        with self.db.connection() as conn:
            total = conn.execute(
                """
                SELECT COUNT(*) AS c FROM community_reports
                WHERE is_deleted = 0 AND is_public_summary_approved = 1
                """
            ).fetchone()["c"]
            rows = conn.execute(
                """
                SELECT public_report_id, title, category, language, approximate_location,
                       event_occurred_at, submitted_at, status, public_summary_redacted, updated_at
                FROM community_reports
                WHERE is_deleted = 0 AND is_public_summary_approved = 1
                ORDER BY submitted_at DESC LIMIT ? OFFSET ?
                """,
                (page_size, offset),
            ).fetchall()
        return {
            "items": [dict(r) for r in rows],
            "total": int(total),
            "page": page,
            "page_size": page_size,
            "visibility_policy": "Only reviewer-approved redacted summaries are published here. Raw anonymous submissions, exact locations, and contact details are never exposed publicly.",
        }

    def delete_by_submitter_receipt(self, public_report_id: str, receipt_token: str) -> str:
        """Allows anonymous submitter to erase their own report using their secret receipt token."""
        with self.db.connection() as conn:
            meta = conn.execute(
                "SELECT receipt_token_hash FROM community_report_private_meta WHERE report_id = ?",
                (public_report_id,),
            ).fetchone()
            if not meta:
                return "not_found"
            if meta["receipt_token_hash"] != _hash_token(receipt_token or ""):
                return "forbidden"
            self._delete_report_files_and_rows(conn, public_report_id)
        self.db.log_audit("community_report_deleted_by_submitter", "community_report", resource_id=public_report_id)
        return "deleted"

    def _delete_report_files_and_rows(self, conn: Any, public_report_id: str) -> None:
        atts = conn.execute(
            "SELECT restricted_storage_path, redacted_storage_path, quarantine_storage_path FROM community_attachments WHERE report_id = ?",
            (public_report_id,),
        ).fetchall()
        for a in atts:
            for p_str in (a["restricted_storage_path"], a["redacted_storage_path"], a["quarantine_storage_path"]):
                if p_str:
                    try:
                        Path(p_str).unlink(missing_ok=True)
                    except Exception:
                        pass
        conn.execute("DELETE FROM community_reports WHERE public_report_id = ?", (public_report_id,))

    # ------------------------------------------------------------------
    # 5. View 4: Authorized Reviewer Intelligence Console
    # ------------------------------------------------------------------
    def list_reviewer_reports(
        self,
        status: Optional[str] = None,
        unmatched_only: bool = False,
        page: int = 1,
        page_size: int = 25,
    ) -> Dict[str, Any]:
        page = max(1, page)
        page_size = max(1, min(100, page_size))
        offset = (page - 1) * page_size
        clauses = ["r.is_deleted = 0"]
        params: List[Any] = []
        if status and status != "all":
            clauses.append("r.status = ?")
            params.append(status)
        if unmatched_only:
            clauses.append("NOT EXISTS (SELECT 1 FROM community_news_matches m WHERE m.report_id = r.public_report_id)")
        where_sql = "WHERE " + " AND ".join(clauses)

        with self.db.connection() as conn:
            total = conn.execute(f"SELECT COUNT(*) AS c FROM community_reports r {where_sql}", tuple(params)).fetchone()["c"]
            rows = conn.execute(
                f"""
                SELECT r.*,
                       (SELECT COUNT(*) FROM community_news_matches m WHERE m.report_id = r.public_report_id) AS matches_count,
                       (SELECT COUNT(*) FROM community_attachments a WHERE a.report_id = r.public_report_id) AS attachments_count
                FROM community_reports r
                {where_sql}
                ORDER BY r.submitted_at DESC LIMIT ? OFFSET ?
                """,
                tuple(params + [page_size, offset]),
            ).fetchall()

        items = []
        for r in rows:
            d = dict(r)
            d["abuse_flags"] = json.loads(d.pop("abuse_flags_json", "[]"))
            d["spam_flags"] = json.loads(d.pop("spam_flags_json", "[]"))
            items.append(d)
        return {"items": items, "total": int(total), "page": page, "page_size": page_size}

    def get_reviewer_report_detail(self, public_report_id: str) -> Optional[Dict[str, Any]]:
        """Full early-signal investigator view (Part 6.6) for authorized reviewers only."""
        with self.db.connection() as conn:
            r_row = conn.execute(
                "SELECT * FROM community_reports WHERE public_report_id = ? AND is_deleted = 0",
                (public_report_id,),
            ).fetchone()
            if not r_row:
                return None
            p_row = conn.execute(
                "SELECT protected_exact_location, optional_contact, additional_observations, location_consent FROM community_report_private_meta WHERE report_id = ?",
                (public_report_id,),
            ).fetchone()
            atts = conn.execute(
                """
                SELECT id, original_filename_safe, media_type, mime_type, size_bytes,
                       sha256_hash, exif_stripped, scan_status, is_quarantined,
                       scanner_engine, scanned_at, scanner_error, created_at
                FROM community_attachments WHERE report_id = ?
                """,
                (public_report_id,),
            ).fetchall()
            reviews = conn.execute(
                "SELECT * FROM community_report_reviews WHERE report_id = ? ORDER BY created_at DESC",
                (public_report_id,),
            ).fetchall()
            matches = conn.execute(
                """
                SELECT m.*, n.title AS article_title, n.publisher AS article_publisher,
                       n.source_url AS article_url, n.published_at AS article_published_at, n.language AS article_language
                FROM community_news_matches m
                JOIN live_news_items n ON n.id = m.article_id
                WHERE m.report_id = ?
                ORDER BY m.created_at DESC
                """,
                (public_report_id,),
            ).fetchall()

        rep = dict(r_row)
        rep["abuse_flags"] = json.loads(rep.pop("abuse_flags_json", "[]"))
        rep["spam_flags"] = json.loads(rep.pop("spam_flags_json", "[]"))
        rep["private_metadata"] = dict(p_row) if p_row else {}
        rep["attachments"] = [
            {**dict(a), "is_quarantined": bool(a["is_quarantined"]), "exif_stripped": bool(a["exif_stripped"])}
            for a in atts
        ]
        rep["review_history"] = [dict(rv) for rv in reviews]
        parsed_matches = []
        for m in matches:
            md = dict(m)
            md["matching_factors"] = json.loads(md.pop("matching_factors_json", "[]"))
            md["matching_evidence"] = json.loads(md.pop("matching_evidence_json", "{}"))
            md["differences"] = json.loads(md.pop("differences_json", "[]"))
            md["reported_before_article_published"] = (
                True if md["reported_before_article_published"] == 1
                else (False if md["reported_before_article_published"] == 0 else None)
            )
            parsed_matches.append(md)
        rep["news_matches"] = parsed_matches

        # Direct answer to Part 6.6 historical early-signal question
        preceded_any = any(m["reported_before_article_published"] is True for m in parsed_matches)
        rep["early_signal_assessment"] = {
            "reported_before_available_database_news": preceded_any if parsed_matches else None,
            "explanation": (
                "Stored timestamps confirm this community report was submitted before at least one matching news article's publication timestamp in the TruthLens database (early observation only; does not imply prediction)."
                if preceded_any
                else (
                    "Matching database articles were published prior to or without verifiable earlier submission timestamp."
                    if parsed_matches
                    else "No matching news articles found in the current TruthLens database yet; preserved as an unresolved early observation."
                )
            ),
        }
        return rep

    def review_report(
        self,
        public_report_id: str,
        reviewer_id: str,
        reviewer_name: str,
        new_status: str,
        notes: str,
        approve_public_summary: Optional[bool] = None,
        abuse_flag: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        if new_status not in COMMUNITY_STATUSES:
            raise ValueError(f"Invalid status '{new_status}'. Allowed: {COMMUNITY_STATUSES}")
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT status, abuse_flags_json, is_public_summary_approved FROM community_reports WHERE public_report_id = ? AND is_deleted = 0",
                (public_report_id,),
            ).fetchone()
            if not row:
                return None
            prev_status = row["status"]
            flags = json.loads(row["abuse_flags_json"] or "[]")
            if abuse_flag and abuse_flag not in flags:
                flags.append(abuse_flag)
            pub_approved = int(row["is_public_summary_approved"])
            if approve_public_summary is not None:
                # Never allow publishing REJECTED or flagged abuse items publicly
                pub_approved = 1 if (approve_public_summary and new_status != "REJECTED" and not abuse_flag) else 0

            conn.execute(
                """
                UPDATE community_reports
                SET status = ?, abuse_flags_json = ?, is_public_summary_approved = ?, updated_at = ?
                WHERE public_report_id = ?
                """,
                (new_status, json.dumps(flags, ensure_ascii=False), pub_approved, now_iso, public_report_id),
            )
            conn.execute(
                """
                INSERT INTO community_report_reviews (
                    id, report_id, reviewer_id, reviewer_name, previous_status,
                    new_status, abuse_flag, notes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"CREV-{uuid.uuid4().hex[:8].upper()}",
                    public_report_id,
                    reviewer_id,
                    reviewer_name,
                    prev_status,
                    new_status,
                    abuse_flag,
                    notes.strip(),
                    now_iso,
                ),
            )
        self.db.log_audit(
            "community_report_reviewed",
            "community_report",
            resource_id=public_report_id,
            actor_id=reviewer_id,
            details={"from": prev_status, "to": new_status, "abuse_flag": abuse_flag},
        )
        return self.get_reviewer_report_detail(public_report_id)

    def review_match(
        self,
        match_id: str,
        reviewer_id: str,
        review_status: str,
        review_notes: str,
    ) -> Optional[Dict[str, Any]]:
        if review_status not in ("confirmed_match", "partial_match", "rejected_false_match", "needs_more_info"):
            raise ValueError("Invalid match review status.")
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            row = conn.execute("SELECT report_id FROM community_news_matches WHERE id = ?", (match_id,)).fetchone()
            if not row:
                return None
            conn.execute(
                """
                UPDATE community_news_matches
                SET review_status = ?, reviewed_by = ?, review_notes = ?, updated_at = ?
                WHERE id = ?
                """,
                (review_status, reviewer_id, review_notes.strip(), now_iso, match_id),
            )
            if review_status == "confirmed_match":
                conn.execute(
                    "UPDATE community_reports SET status = 'INDEPENDENTLY_CORROBORATED', updated_at = ? WHERE public_report_id = ?",
                    (now_iso, row["report_id"]),
                )
            elif review_status == "partial_match":
                conn.execute(
                    "UPDATE community_reports SET status = 'PARTIALLY_CORROBORATED', updated_at = ? WHERE public_report_id = ?",
                    (now_iso, row["report_id"]),
                )
        return {"match_id": match_id, "report_id": row["report_id"], "review_status": review_status, "updated_at": now_iso}

    def reviewer_delete_report(self, public_report_id: str, reviewer_id: str) -> bool:
        with self.db.connection() as conn:
            row = conn.execute("SELECT public_report_id FROM community_reports WHERE public_report_id = ?", (public_report_id,)).fetchone()
            if not row:
                return False
            self._delete_report_files_and_rows(conn, public_report_id)
        self.db.log_audit("community_report_deleted_by_reviewer", "community_report", resource_id=public_report_id, actor_id=reviewer_id)
        return True

    def expire_old_reports(self) -> int:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                UPDATE community_reports
                SET status = 'EXPIRED', updated_at = ?
                WHERE retention_expires_at < ? AND status NOT IN ('INDEPENDENTLY_CORROBORATED', 'EXPIRED', 'REJECTED')
                """,
                (now_iso, now_iso),
            )
            return int(cur.rowcount or 0)


community_signal_service = CommunitySignalService()
