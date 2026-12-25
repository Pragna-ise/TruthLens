"""
TruthLens 2.0 Investigation History, Media, Job & Review Persistence Service (Part 11)
--------------------------------------------------------------------------------------
Records full provenance for every investigation (never stores a verdict without its
evidence passages and model version metadata). Supports pagination, search, filters,
human reviews, background processing jobs, and audit logging.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..db.database import TruthLensDatabase, db


class HistoryService:
    """Relational repository for investigations, media uploads, jobs, reviews, and reports."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db

    def save_investigation(
        self,
        payload: Dict[str, Any],
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Persist an investigation, its claims, sources, passages, verdicts, and shareable report."""
        inv_id = payload["investigation_id"]
        created_at = payload["created_at"]
        prov = payload.get("provenance") or {}
        det_lang = (payload.get("detected_language") or {}).get("code", "unknown")

        share_token = secrets.token_urlsafe(12)
        report_id = f"RPT-{uuid.uuid4().hex[:10].upper()}"

        # Attach shareable report info into payload before snapshotting
        stored_payload = dict(payload)
        stored_payload["share_token"] = share_token
        stored_payload["report_id"] = report_id

        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO investigations (
                    id, user_id, input_type, title, original_input, source_url,
                    detected_language, requested_language, overall_verdict,
                    reasoning_summary, engine_version, model_status_json,
                    full_payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    inv_id,
                    user_id,
                    payload.get("input_type", "text"),
                    payload.get("title", ""),
                    payload.get("original_input", ""),
                    payload.get("source_url"),
                    det_lang,
                    payload.get("requested_language", det_lang),
                    payload.get("overall_verdict", "INSUFFICIENT_EVIDENCE"),
                    payload.get("reasoning_summary", ""),
                    prov.get("engine_version", "truthlens-evidence-engine-2.0.0"),
                    json.dumps(prov.get("ml_models_status", {}), ensure_ascii=False),
                    json.dumps(stored_payload, ensure_ascii=False),
                    created_at,
                ),
            )

            for clm in payload.get("claims") or []:
                claim_id = f"CLM-{inv_id[-8:]}-{clm['claim_index']:02d}"
                conn.execute(
                    """
                    INSERT INTO claims (
                        id, investigation_id, claim_index, claim_text, language,
                        statement_type, is_checkable, entities_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        claim_id,
                        inv_id,
                        int(clm["claim_index"]),
                        clm["text"],
                        clm.get("language", det_lang),
                        clm.get("statement_type", "factual_claim"),
                        1 if clm.get("is_checkable") else 0,
                        json.dumps(clm.get("entities") or {}, ensure_ascii=False),
                    ),
                )

                suff = clm.get("sufficiency") or {}
                conn.execute(
                    """
                    INSERT INTO verdicts (
                        id, investigation_id, claim_id, verdict_label, sufficiency_level,
                        abstained, reasoning_summary, limitations_json,
                        model_provenance_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"VRD-{uuid.uuid4().hex[:10].upper()}",
                        inv_id,
                        claim_id,
                        clm.get("verdict", "INSUFFICIENT_EVIDENCE"),
                        suff.get("sufficiency_level", "insufficient"),
                        1 if suff.get("abstained") else 0,
                        clm.get("reasoning_summary", ""),
                        json.dumps(clm.get("limitations") or [], ensure_ascii=False),
                        json.dumps(prov, ensure_ascii=False),
                        created_at,
                    ),
                )

                for ev in clm.get("evaluated_evidence") or []:
                    pub = ev.get("publisher") or "Unknown"
                    src_id = "SRC-" + hashlib.sha256(f"{pub}|{ev.get('source_url') or ''}".encode("utf-8")).hexdigest()[:12].upper()
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO evidence_sources (
                            id, publisher, source_url, source_category, jurisdiction, first_seen_at
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            src_id,
                            pub,
                            ev.get("source_url"),
                            ev.get("source_category", "unclassified_web"),
                            ev.get("jurisdiction"),
                            created_at,
                        ),
                    )
                    conn.execute(
                        """
                        INSERT INTO evidence_passages (
                            id, investigation_id, claim_id, source_id, passage_ref,
                            excerpt, publication_date, retrieval_date, language, stance,
                            relevance_score, is_independent, lineage_cluster_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f"PSG-{uuid.uuid4().hex[:10].upper()}",
                            inv_id,
                            claim_id,
                            src_id,
                            ev.get("passage_id", "unknown"),
                            ev.get("excerpt", ""),
                            ev.get("publication_date"),
                            ev.get("retrieval_date", created_at),
                            ev.get("language", "en"),
                            ev.get("stance", "adds_context"),
                            float((ev.get("scores") or {}).get("rerank_score", 0.0)),
                            1 if ev.get("is_independent_source", True) else 0,
                            ev.get("lineage_cluster_id"),
                        ),
                    )

            conn.execute(
                """
                INSERT INTO reports (id, investigation_id, share_token, format, report_snapshot_json, created_at)
                VALUES (?, ?, ?, 'json', ?, ?)
                """,
                (
                    report_id,
                    inv_id,
                    share_token,
                    json.dumps(stored_payload, ensure_ascii=False),
                    created_at,
                ),
            )

        self.db.log_audit(
            action="investigation_created",
            resource_type="investigation",
            resource_id=inv_id,
            actor_id=user_id,
            details={"verdict": payload.get("overall_verdict"), "input_type": payload.get("input_type")},
        )
        return stored_payload

    def list_investigations(
        self,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        verdict: Optional[str] = None,
        language: Optional[str] = None,
        input_type: Optional[str] = None,
        user_id: Optional[str] = None,
        viewer_id: Optional[str] = None,
        viewer_role: str = "anonymous",
    ) -> Dict[str, Any]:
        page = max(1, page)
        page_size = max(1, min(100, page_size))
        offset = (page - 1) * page_size

        clauses: List[str] = []
        params: List[Any] = []

        if search:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(original_input) LIKE ? OR LOWER(reasoning_summary) LIKE ?)")
            like = f"%{search.strip().lower()}%"
            params.extend([like, like, like])
        if verdict and verdict.lower() != "all":
            clauses.append("overall_verdict = ?")
            params.append(verdict.upper())
        if language and language.lower() != "all":
            clauses.append("detected_language = ?")
            params.append(language.lower())
        if input_type and input_type.lower() != "all":
            clauses.append("input_type = ?")
            params.append(input_type.lower())
        # Strict private-record isolation (Rule 17): never expose private user rows to anonymous/other users
        if user_id:
            clauses.append("user_id = ?")
            params.append(user_id)
        elif viewer_role == "admin":
            pass
        elif viewer_id:
            clauses.append("(user_id IS NULL OR user_id = ?)")
            params.append(viewer_id)
        else:
            clauses.append("user_id IS NULL")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with self.db.connection() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS c FROM investigations {where_sql}", tuple(params)
            ).fetchone()["c"]
            rows = conn.execute(
                f"""
                SELECT i.id, i.input_type, i.title, i.original_input, i.source_url,
                       i.detected_language, i.overall_verdict, i.reasoning_summary,
                       i.engine_version, i.created_at,
                       r.share_token,
                       (SELECT COUNT(*) FROM claims c WHERE c.investigation_id = i.id) AS claims_count,
                       (SELECT COUNT(*) FROM evidence_passages ep WHERE ep.investigation_id = i.id) AS evidence_count
                FROM investigations i
                LEFT JOIN reports r ON r.investigation_id = i.id
                {where_sql}
                ORDER BY i.created_at DESC
                LIMIT ? OFFSET ?
                """,
                tuple(params + [page_size, offset]),
            ).fetchall()

        items = [dict(r) for r in rows]
        return {
            "items": items,
            "total": int(total),
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (int(total) + page_size - 1) // page_size) if total else 0,
        }

    def get_investigation(
        self,
        investigation_id: str,
        viewer_id: Optional[str] = None,
        viewer_role: str = "anonymous",
        bypass_ownership: bool = False,
    ) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT user_id, full_payload_json FROM investigations WHERE id = ?", (investigation_id,)
            ).fetchone()
            if not row:
                return None
            owner_id = row["user_id"]
            if not bypass_ownership and owner_id and viewer_role != "admin" and viewer_id != owner_id:
                raise PermissionError("Access denied to another user's private investigation.")
            payload = json.loads(row["full_payload_json"])
            reviews = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT id, reviewer_name, assessed_verdict, notes, created_at
                    FROM human_reviews WHERE investigation_id = ? ORDER BY created_at DESC
                    """,
                    (investigation_id,),
                ).fetchall()
            ]
        payload["human_reviews"] = reviews
        return payload

    def delete_investigation(
        self,
        investigation_id: str,
        actor_id: Optional[str] = None,
        actor_role: str = "user",
    ) -> str:
        """
        Owner-enforced deletion: if an investigation is owned by a specific `user_id`,
        only that user or an `admin` may delete it (returns 'deleted', 'forbidden', or 'not_found').
        """
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT user_id FROM investigations WHERE id = ?", (investigation_id,)
            ).fetchone()
            if not row:
                return "not_found"
            owner_id = row["user_id"]
            if owner_id and actor_role != "admin" and actor_id != owner_id:
                return "forbidden"
            conn.execute("DELETE FROM investigations WHERE id = ?", (investigation_id,))
        self.db.log_audit(
            action="investigation_deleted",
            resource_type="investigation",
            resource_id=investigation_id,
            actor_id=actor_id,
        )
        return "deleted"

    def purge_expired_data(self, retention_days: int = 30, actor_id: Optional[str] = None) -> Dict[str, Any]:
        """Real privacy & retention enforcement: purge expired records & stale temporary media."""
        from datetime import timedelta
        from ..core.config import settings

        cutoff = (datetime.now(timezone.utc) - timedelta(days=max(1, retention_days))).isoformat()
        counts: Dict[str, int] = {}
        with self.db.connection() as conn:
            for tbl in ("investigations", "deepfake_analyses", "emotion_analyses", "processing_jobs", "uploaded_media"):
                cur = conn.execute(f"DELETE FROM {tbl} WHERE created_at < ?", (cutoff,))
                counts[tbl] = int(cur.rowcount)

        # Clean stale temporary upload files older than retention_days
        tmp_removed = 0
        cutoff_ts = (datetime.now(timezone.utc) - timedelta(days=max(1, retention_days))).timestamp()
        for folder in (settings.TMP_DIR, settings.UPLOAD_DIR):
            if folder.exists():
                for fpath in folder.rglob("*"):
                    if fpath.is_file():
                        try:
                            if fpath.stat().st_mtime < cutoff_ts:
                                fpath.unlink(missing_ok=True)
                                tmp_removed += 1
                        except Exception:
                            pass

        self.db.log_audit(
            action="retention_purge_executed",
            resource_type="privacy",
            actor_id=actor_id,
            details={"retention_days": retention_days, "deleted_rows": counts, "tmp_files_removed": tmp_removed},
        )
        return {
            "retention_days": retention_days,
            "cutoff_utc": cutoff,
            "deleted_rows": counts,
            "tmp_files_removed": tmp_removed,
        }

    def purge_user_data(self, user_id: str) -> Dict[str, Any]:
        """GDPR-style right-to-erasure: delete all investigations, media, deepfake & emotion records owned by user."""
        counts: Dict[str, int] = {}
        with self.db.connection() as conn:
            for tbl in ("investigations", "deepfake_analyses", "emotion_analyses", "processing_jobs", "uploaded_media"):
                cur = conn.execute(f"DELETE FROM {tbl} WHERE user_id = ?", (user_id,))
                counts[tbl] = int(cur.rowcount)
        self.db.log_audit(
            action="user_data_erased",
            resource_type="privacy",
            resource_id=user_id,
            actor_id=user_id,
            details=counts,
        )
        return {"user_id": user_id, "deleted_rows": counts}

    def add_human_review(
        self,
        investigation_id: str,
        reviewer_name: str,
        assessed_verdict: str,
        notes: str,
        reviewer_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        if not self.get_investigation(investigation_id, bypass_ownership=True):
            return None
        review_id = f"REV-{uuid.uuid4().hex[:10].upper()}"
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO human_reviews (id, investigation_id, reviewer_id, reviewer_name, assessed_verdict, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (review_id, investigation_id, reviewer_id, reviewer_name, assessed_verdict.upper(), notes, now_iso),
            )
        self.db.log_audit(
            action="human_review_added",
            resource_type="human_review",
            resource_id=review_id,
            actor_id=reviewer_id,
            details={"investigation_id": investigation_id, "assessed_verdict": assessed_verdict.upper()},
        )
        return {
            "id": review_id,
            "investigation_id": investigation_id,
            "reviewer_name": reviewer_name,
            "assessed_verdict": assessed_verdict.upper(),
            "notes": notes,
            "created_at": now_iso,
        }

    def save_uploaded_media(
        self,
        modality: str,
        file_meta: Dict[str, Any],
        extra_metadata: Dict[str, Any],
        investigation_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> str:
        media_id = f"MED-{uuid.uuid4().hex[:10].upper()}"
        now_iso = datetime.now(timezone.utc).isoformat()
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
                    file_meta.get("original_filename", ""),
                    file_meta.get("stored_filename", ""),
                    file_meta.get("mime_type", ""),
                    int(file_meta.get("size_bytes", 0)),
                    file_meta.get("sha256", ""),
                    json.dumps(extra_metadata, ensure_ascii=False),
                    now_iso,
                ),
            )
        return media_id

    def create_job(self, job_type: str, media_id: Optional[str] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
        job_id = f"JOB-{uuid.uuid4().hex[:10].upper()}"
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO processing_jobs (
                    id, user_id, job_type, status, media_id, investigation_id,
                    result_json, error_message, created_at, updated_at
                ) VALUES (?, ?, ?, 'queued', ?, NULL, NULL, NULL, ?, ?)
                """,
                (job_id, user_id, job_type, media_id, now_iso, now_iso),
            )
        return {"job_id": job_id, "job_type": job_type, "status": "queued", "created_at": now_iso}

    def update_job(
        self,
        job_id: str,
        status: str,
        result: Optional[Dict[str, Any]] = None,
        investigation_id: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            conn.execute(
                """
                UPDATE processing_jobs
                SET status = ?, result_json = ?, investigation_id = ?, error_message = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    json.dumps(result, ensure_ascii=False) if result is not None else None,
                    investigation_id,
                    error_message,
                    now_iso,
                    job_id,
                ),
            )

    def get_job(
        self,
        job_id: str,
        viewer_id: Optional[str] = None,
        viewer_role: str = "anonymous",
    ) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM processing_jobs WHERE id = ?", (job_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            owner_id = d.get("user_id")
            if owner_id and viewer_role != "admin" and viewer_id != owner_id:
                raise PermissionError("Access denied to another user's private processing job.")
            d["result"] = json.loads(d["result_json"]) if d.get("result_json") else None
            d.pop("result_json", None)
            return d

    def cancel_job(
        self,
        job_id: str,
        viewer_id: Optional[str] = None,
        viewer_role: str = "anonymous",
    ) -> str:
        """Safely cancel a queued or processing job (owner-enforced)."""
        with self.db.connection() as conn:
            row = conn.execute("SELECT user_id, status FROM processing_jobs WHERE id = ?", (job_id,)).fetchone()
            if not row:
                return "not_found"
            owner_id = row["user_id"]
            if owner_id and viewer_role != "admin" and viewer_id != owner_id:
                return "forbidden"
            if row["status"] in ("completed", "failed", "cancelled"):
                return f"already_{row['status']}"
            now_iso = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "UPDATE processing_jobs SET status = 'cancelled', error_message = 'Cancelled by user.', updated_at = ? WHERE id = ?",
                (now_iso, job_id),
            )
        self.db.log_audit("job_cancelled", "processing_job", job_id, actor_id=viewer_id)
        return "cancelled"

    def list_jobs(
        self,
        limit: int = 20,
        viewer_id: Optional[str] = None,
        viewer_role: str = "anonymous",
    ) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            if viewer_role == "admin":
                rows = conn.execute(
                    """
                    SELECT id, job_type, status, media_id, investigation_id, error_message, created_at, updated_at
                    FROM processing_jobs ORDER BY created_at DESC LIMIT ?
                    """,
                    (max(1, min(100, limit)),),
                ).fetchall()
            elif viewer_id:
                rows = conn.execute(
                    """
                    SELECT id, job_type, status, media_id, investigation_id, error_message, created_at, updated_at
                    FROM processing_jobs WHERE user_id IS NULL OR user_id = ?
                    ORDER BY created_at DESC LIMIT ?
                    """,
                    (viewer_id, max(1, min(100, limit))),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, job_type, status, media_id, investigation_id, error_message, created_at, updated_at
                    FROM processing_jobs WHERE user_id IS NULL
                    ORDER BY created_at DESC LIMIT ?
                    """,
                    (max(1, min(100, limit)),),
                ).fetchall()
        return [dict(r) for r in rows]

    def get_summary_stats(self) -> Dict[str, Any]:
        """Genuine persisted statistics (zero hardcoded numbers)."""
        with self.db.connection() as conn:
            total_inv = conn.execute("SELECT COUNT(*) AS c FROM investigations").fetchone()["c"]
            by_verdict = {
                r["overall_verdict"]: r["c"]
                for r in conn.execute(
                    "SELECT overall_verdict, COUNT(*) AS c FROM investigations GROUP BY overall_verdict"
                ).fetchall()
            }
            by_lang = {
                r["detected_language"]: r["c"]
                for r in conn.execute(
                    "SELECT detected_language, COUNT(*) AS c FROM investigations GROUP BY detected_language"
                ).fetchall()
            }
            total_media = conn.execute("SELECT COUNT(*) AS c FROM uploaded_media").fetchone()["c"]
            total_reviews = conn.execute("SELECT COUNT(*) AS c FROM human_reviews").fetchone()["c"]
        return {
            "total_investigations": int(total_inv),
            "by_verdict": by_verdict,
            "by_language": by_lang,
            "total_media_analyzed": int(total_media),
            "total_human_reviews": int(total_reviews),
        }


history_service = HistoryService()
