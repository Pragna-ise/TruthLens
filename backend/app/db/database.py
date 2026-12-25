"""
TruthLens 2.0 Relational Persistence Engine (11-Table Normalized Schema)
-----------------------------------------------------------------------
Entities:
  1. users
  2. investigations
  3. claims
  4. evidence_sources
  5. evidence_passages
  6. verdicts
  7. uploaded_media
  8. processing_jobs
  9. reports
  10. human_reviews
  11. audit_logs

Runs natively on SQLite with foreign keys & WAL enabled for zero-Docker local development,
while mirroring the exact SQLAlchemy/Alembic PostgreSQL schema in `sqlalchemy_models.py`
and `backend/alembic/versions/0001_initial_schema.py`.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from ..core.config import settings

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS investigations (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    input_type TEXT NOT NULL,
    title TEXT NOT NULL,
    original_input TEXT NOT NULL,
    source_url TEXT,
    detected_language TEXT NOT NULL,
    requested_language TEXT NOT NULL,
    overall_verdict TEXT NOT NULL,
    reasoning_summary TEXT NOT NULL,
    engine_version TEXT NOT NULL,
    model_status_json TEXT NOT NULL,
    full_payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_investigations_created ON investigations(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_investigations_verdict ON investigations(overall_verdict);
CREATE INDEX IF NOT EXISTS idx_investigations_lang ON investigations(detected_language);

CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
    claim_index INTEGER NOT NULL,
    claim_text TEXT NOT NULL,
    language TEXT NOT NULL,
    statement_type TEXT NOT NULL,
    is_checkable INTEGER NOT NULL,
    entities_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_claims_inv ON claims(investigation_id);

CREATE TABLE IF NOT EXISTS evidence_sources (
    id TEXT PRIMARY KEY,
    publisher TEXT NOT NULL,
    source_url TEXT,
    source_category TEXT NOT NULL,
    jurisdiction TEXT,
    first_seen_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence_passages (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
    claim_id TEXT REFERENCES claims(id) ON DELETE CASCADE,
    source_id TEXT REFERENCES evidence_sources(id) ON DELETE SET NULL,
    passage_ref TEXT NOT NULL,
    excerpt TEXT NOT NULL,
    publication_date TEXT,
    retrieval_date TEXT NOT NULL,
    language TEXT NOT NULL,
    stance TEXT NOT NULL,
    relevance_score REAL NOT NULL,
    is_independent INTEGER NOT NULL DEFAULT 1,
    lineage_cluster_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_passages_inv ON evidence_passages(investigation_id);

CREATE TABLE IF NOT EXISTS verdicts (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
    claim_id TEXT REFERENCES claims(id) ON DELETE CASCADE,
    verdict_label TEXT NOT NULL,
    sufficiency_level TEXT NOT NULL,
    abstained INTEGER NOT NULL DEFAULT 0,
    reasoning_summary TEXT NOT NULL,
    limitations_json TEXT NOT NULL,
    model_provenance_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_verdicts_inv ON verdicts(investigation_id);

CREATE TABLE IF NOT EXISTS uploaded_media (
    id TEXT PRIMARY KEY,
    investigation_id TEXT REFERENCES investigations(id) ON DELETE SET NULL,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    modality TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS processing_jobs (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    job_type TEXT NOT NULL,
    status TEXT NOT NULL,
    media_id TEXT REFERENCES uploaded_media(id) ON DELETE SET NULL,
    investigation_id TEXT REFERENCES investigations(id) ON DELETE SET NULL,
    result_json TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON processing_jobs(status);

CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
    share_token TEXT UNIQUE NOT NULL,
    format TEXT NOT NULL DEFAULT 'json',
    report_snapshot_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reports_token ON reports(share_token);

CREATE TABLE IF NOT EXISTS human_reviews (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
    reviewer_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    reviewer_name TEXT NOT NULL,
    assessed_verdict TEXT NOT NULL,
    notes TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reviews_inv ON human_reviews(investigation_id);

CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    actor_id TEXT,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    details_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at DESC);

CREATE TABLE IF NOT EXISTS live_news_items (
    id TEXT PRIMARY KEY,
    provider_id TEXT NOT NULL,
    publisher TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    source_url TEXT NOT NULL,
    thumbnail_url TEXT,
    language TEXT NOT NULL,
    category TEXT NOT NULL,
    source_category TEXT NOT NULL,
    jurisdiction TEXT,
    published_at TEXT,
    retrieved_at TEXT NOT NULL,
    entities_json TEXT NOT NULL,
    emotion_summary_json TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED_FEED_ITEM',
    investigation_id TEXT REFERENCES investigations(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_news_published ON live_news_items(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_news_lang ON live_news_items(language);
CREATE INDEX IF NOT EXISTS idx_news_category ON live_news_items(category);

CREATE TABLE IF NOT EXISTS deepfake_analyses (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    modality TEXT NOT NULL,
    filename TEXT NOT NULL,
    verdict TEXT NOT NULL,
    summary TEXT NOT NULL,
    anomaly_count INTEGER NOT NULL DEFAULT 0,
    model_version TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_deepfake_created ON deepfake_analyses(created_at DESC);

CREATE TABLE IF NOT EXISTS emotion_analyses (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    modalities_json TEXT NOT NULL,
    language TEXT NOT NULL,
    dominant_emotion TEXT NOT NULL,
    distribution_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_emotion_created ON emotion_analyses(created_at DESC);

-- TruthLens 2.4 Shared Schema: Narrative Evolution Intelligence & Information DNA
CREATE TABLE IF NOT EXISTS narrative_investigations (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    mode TEXT NOT NULL DEFAULT 'narrative',
    title TEXT NOT NULL,
    event_description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'completed',
    summary_json TEXT NOT NULL,
    full_payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_narr_inv_user_created ON narrative_investigations(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_narr_inv_mode ON narrative_investigations(mode);

CREATE TABLE IF NOT EXISTS narrative_events (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES narrative_investigations(id) ON DELETE CASCADE,
    cluster_label TEXT NOT NULL,
    canonical_entities_json TEXT NOT NULL,
    event_date_range TEXT,
    location TEXT,
    user_corrected INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_narr_events_inv ON narrative_events(investigation_id);

CREATE TABLE IF NOT EXISTS narrative_articles (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES narrative_investigations(id) ON DELETE CASCADE,
    event_id TEXT REFERENCES narrative_events(id) ON DELETE SET NULL,
    live_news_id TEXT REFERENCES live_news_items(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    publisher TEXT NOT NULL,
    source_url TEXT,
    canonical_url TEXT,
    language TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    published_at TEXT,
    updated_at TEXT,
    retrieved_at TEXT NOT NULL,
    timestamp_provenance TEXT NOT NULL DEFAULT 'retrieval_only',
    source_type TEXT NOT NULL DEFAULT 'news_article',
    agency_attribution TEXT,
    citations_json TEXT NOT NULL,
    quotes_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_narr_articles_inv ON narrative_articles(investigation_id);
CREATE INDEX IF NOT EXISTS idx_narr_articles_event ON narrative_articles(event_id);

CREATE TABLE IF NOT EXISTS narrative_claims (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES narrative_investigations(id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES narrative_articles(id) ON DELETE CASCADE,
    event_id TEXT REFERENCES narrative_events(id) ON DELETE SET NULL,
    subject TEXT,
    predicate TEXT,
    object_text TEXT,
    quantity_value REAL,
    quantity_unit TEXT,
    normalized_value REAL,
    claim_date TEXT,
    reporting_period TEXT,
    location TEXT,
    entities_json TEXT NOT NULL,
    modality TEXT NOT NULL DEFAULT 'asserted',
    original_sentence TEXT NOT NULL,
    language TEXT NOT NULL,
    evolution_status TEXT NOT NULL DEFAULT 'unverified',
    verification_verdict TEXT
);
CREATE INDEX IF NOT EXISTS idx_narr_claims_inv ON narrative_claims(investigation_id);
CREATE INDEX IF NOT EXISTS idx_narr_claims_article ON narrative_claims(article_id);

CREATE TABLE IF NOT EXISTS narrative_relationships (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES narrative_investigations(id) ON DELETE CASCADE,
    relation_domain TEXT NOT NULL,
    source_node_id TEXT NOT NULL,
    target_node_id TEXT NOT NULL,
    relationship_type TEXT NOT NULL,
    explanation TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_narr_rel_inv ON narrative_relationships(investigation_id);
CREATE INDEX IF NOT EXISTS idx_narr_rel_domain ON narrative_relationships(relation_domain);

CREATE TABLE IF NOT EXISTS narrative_timeline_events (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES narrative_investigations(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    timestamp_value TEXT,
    timestamp_type TEXT NOT NULL,
    source_article_id TEXT REFERENCES narrative_articles(id) ON DELETE SET NULL,
    source_url TEXT,
    publisher TEXT,
    language TEXT,
    summary TEXT NOT NULL,
    details_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_narr_timeline_inv ON narrative_timeline_events(investigation_id);

-- TruthLens 2.5 Live News Source Management, Continuous Processing, SSE Events & Community Signal
CREATE TABLE IF NOT EXISTS news_sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    language TEXT NOT NULL,
    category TEXT NOT NULL,
    source_category TEXT NOT NULL,
    jurisdiction TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    poll_interval_seconds INTEGER NOT NULL DEFAULT 300,
    health_state TEXT NOT NULL DEFAULT 'HEALTHY',
    last_attempted_at TEXT,
    last_succeeded_at TEXT,
    articles_retrieved_total INTEGER NOT NULL DEFAULT 0,
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    last_http_status INTEGER,
    last_error TEXT,
    etag TEXT,
    last_modified TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_news_sources_active ON news_sources(is_active, health_state);

CREATE TABLE IF NOT EXISTS source_health_history (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES news_sources(id) ON DELETE CASCADE,
    attempted_at TEXT NOT NULL,
    health_state TEXT NOT NULL,
    http_status INTEGER,
    articles_new INTEGER NOT NULL DEFAULT 0,
    articles_updated INTEGER NOT NULL DEFAULT 0,
    error_detail TEXT,
    latency_ms REAL
);
CREATE INDEX IF NOT EXISTS idx_source_health_hist_src ON source_health_history(source_id, attempted_at DESC);

CREATE TABLE IF NOT EXISTS live_article_processing (
    article_id TEXT PRIMARY KEY REFERENCES live_news_items(id) ON DELETE CASCADE,
    processing_status TEXT NOT NULL DEFAULT 'pending',
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    content_hash TEXT,
    claims_json TEXT NOT NULL DEFAULT '[]',
    db_verification_verdict TEXT,
    db_verification_json TEXT,
    dna_dependencies_json TEXT,
    community_matches_count INTEGER NOT NULL DEFAULT 0,
    processed_at TEXT,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_live_proc_status ON live_article_processing(processing_status, updated_at DESC);

CREATE TABLE IF NOT EXISTS live_events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT UNIQUE NOT NULL,
    event_type TEXT NOT NULL,
    scope TEXT NOT NULL DEFAULT 'public',
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_live_events_created ON live_events(created_at DESC);

CREATE TABLE IF NOT EXISTS community_reports (
    public_report_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    language TEXT NOT NULL,
    normalized_search_text TEXT NOT NULL,
    approximate_location TEXT NOT NULL,
    event_occurred_at TEXT,
    submitted_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'UNVERIFIED_COMMUNITY_REPORT',
    public_summary_redacted TEXT NOT NULL,
    is_public_summary_approved INTEGER NOT NULL DEFAULT 0,
    abuse_flags_json TEXT NOT NULL DEFAULT '[]',
    retention_expires_at TEXT NOT NULL,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    content_fingerprint TEXT,
    duplicate_of_report_id TEXT,
    spam_flags_json TEXT NOT NULL DEFAULT '[]'
);
CREATE INDEX IF NOT EXISTS idx_comm_reports_status ON community_reports(status, submitted_at DESC);
CREATE INDEX IF NOT EXISTS idx_comm_reports_lang ON community_reports(language);

CREATE TABLE IF NOT EXISTS community_report_private_meta (
    report_id TEXT PRIMARY KEY REFERENCES community_reports(public_report_id) ON DELETE CASCADE,
    protected_exact_location TEXT,
    optional_contact TEXT,
    additional_observations TEXT,
    location_consent INTEGER NOT NULL DEFAULT 0,
    receipt_token_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS community_attachments (
    id TEXT PRIMARY KEY,
    report_id TEXT NOT NULL REFERENCES community_reports(public_report_id) ON DELETE CASCADE,
    original_filename_safe TEXT NOT NULL,
    media_type TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    sha256_hash TEXT NOT NULL,
    restricted_storage_path TEXT NOT NULL,
    redacted_storage_path TEXT,
    exif_stripped INTEGER NOT NULL DEFAULT 0,
    scan_status TEXT NOT NULL DEFAULT 'quarantined_scanner_unavailable',
    created_at TEXT NOT NULL,
    quarantine_storage_path TEXT,
    is_quarantined INTEGER NOT NULL DEFAULT 1,
    scanner_engine TEXT,
    scanned_at TEXT,
    scanner_error TEXT
);
CREATE INDEX IF NOT EXISTS idx_comm_attach_report ON community_attachments(report_id);

CREATE TABLE IF NOT EXISTS community_report_reviews (
    id TEXT PRIMARY KEY,
    report_id TEXT NOT NULL REFERENCES community_reports(public_report_id) ON DELETE CASCADE,
    reviewer_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    reviewer_name TEXT NOT NULL,
    previous_status TEXT NOT NULL,
    new_status TEXT NOT NULL,
    abuse_flag TEXT,
    notes TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_comm_reviews_report ON community_report_reviews(report_id, created_at DESC);

CREATE TABLE IF NOT EXISTS community_news_matches (
    id TEXT PRIMARY KEY,
    report_id TEXT NOT NULL REFERENCES community_reports(public_report_id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES live_news_items(id) ON DELETE CASCADE,
    relationship_type TEXT NOT NULL DEFAULT 'COMMUNITY_REPORT_TO_NEWS_MATCH',
    matching_factors_json TEXT NOT NULL,
    matching_evidence_json TEXT NOT NULL,
    differences_json TEXT NOT NULL,
    reported_before_article_published INTEGER,
    temporal_summary TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'pending_review',
    reviewed_by TEXT REFERENCES users(id) ON DELETE SET NULL,
    review_notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(report_id, article_id)
);
CREATE INDEX IF NOT EXISTS idx_comm_matches_report ON community_news_matches(report_id);
CREATE INDEX IF NOT EXISTS idx_comm_matches_article ON community_news_matches(article_id);

-- TruthLens 2.8 Per-Article Emotion Intelligence (Idempotent per article_id + modality)
CREATE TABLE IF NOT EXISTS article_emotion_analyses (
    id TEXT PRIMARY KEY,
    article_id TEXT NOT NULL REFERENCES live_news_items(id) ON DELETE CASCADE,
    modality TEXT NOT NULL DEFAULT 'textual',
    language TEXT NOT NULL DEFAULT 'unknown',
    model_name TEXT NOT NULL,
    model_version TEXT NOT NULL,
    analysis_status TEXT NOT NULL DEFAULT 'pending',
    dominant_emotion TEXT,
    secondary_emotions_json TEXT NOT NULL DEFAULT '[]',
    detected_emotions_json TEXT NOT NULL DEFAULT '[]',
    sentiment TEXT,
    intensity_band TEXT,
    subjectivity_label TEXT,
    headline_emotion_json TEXT,
    body_emotion_json TEXT,
    headline_body_diff_json TEXT,
    scores_json TEXT NOT NULL DEFAULT '{}',
    supporting_excerpts_json TEXT NOT NULL DEFAULT '[]',
    sentence_progression_json TEXT,
    media_timeline_json TEXT,
    limitations_json TEXT NOT NULL DEFAULT '[]',
    error_message TEXT,
    analyzed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(article_id, modality)
);
CREATE INDEX IF NOT EXISTS idx_art_emo_article ON article_emotion_analyses(article_id);
CREATE INDEX IF NOT EXISTS idx_art_emo_status ON article_emotion_analyses(analysis_status);
CREATE INDEX IF NOT EXISTS idx_art_emo_dominant ON article_emotion_analyses(dominant_emotion);
"""


def _resolve_sqlite_path(db_url: str) -> str:
    if db_url == ":memory:" or db_url.startswith("sqlite:///:memory:"):
        return ":memory:"
    return settings.resolve_sqlite_path(db_url)


class TruthLensDatabase:
    """Thread-safe relational persistence manager with parameterized queries and schema init."""

    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or settings.DATABASE_URL
        self.sqlite_path = _resolve_sqlite_path(self.database_url)
        self._lock = threading.Lock()
        self._shared_mem_conn: Optional[sqlite3.Connection] = None
        if self.sqlite_path == ":memory:":
            self._shared_mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._shared_mem_conn.row_factory = sqlite3.Row
        self.init_db()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        if self._shared_mem_conn is not None:
            with self._lock:
                yield self._shared_mem_conn
                self._shared_mem_conn.commit()
            return

        conn = sqlite3.connect(self.sqlite_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        with self.connection() as conn:
            conn.executescript(SCHEMA_SQL)
            # Non-destructive additive column ensure for pre-v2.6 SQLite databases
            self._ensure_columns(
                conn,
                "community_attachments",
                [
                    ("quarantine_storage_path", "TEXT"),
                    ("is_quarantined", "INTEGER NOT NULL DEFAULT 1"),
                    ("scanner_engine", "TEXT"),
                    ("scanned_at", "TEXT"),
                    ("scanner_error", "TEXT"),
                ],
            )
            self._ensure_columns(
                conn,
                "community_reports",
                [
                    ("content_fingerprint", "TEXT"),
                    ("duplicate_of_report_id", "TEXT"),
                    ("spam_flags_json", "TEXT NOT NULL DEFAULT '[]'"),
                ],
            )

    @staticmethod
    def _ensure_columns(conn: sqlite3.Connection, table: str, cols: List[tuple[str, str]]) -> None:
        existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        for col_name, col_def in cols:
            if col_name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")

    def health_check(self) -> Dict[str, Any]:
        try:
            with self.connection() as conn:
                tables = [
                    r["name"]
                    for r in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                    ).fetchall()
                ]
                inv_count = conn.execute("SELECT COUNT(*) AS c FROM investigations").fetchone()["c"]
                job_count = conn.execute("SELECT COUNT(*) AS c FROM processing_jobs").fetchone()["c"]
            return {
                "status": "connected",
                "engine": "sqlite" if self.database_url.startswith("sqlite") or self.sqlite_path else "postgresql",
                "tables_count": len(tables),
                "tables": sorted(tables),
                "investigations_stored": int(inv_count),
                "jobs_stored": int(job_count),
            }
        except Exception as exc:
            return {"status": "error", "error": type(exc).__name__}

    def log_audit(
        self,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        actor_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        import uuid

        now_iso = datetime.now(timezone.utc).isoformat()
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (id, actor_id, action, resource_type, resource_id, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"AUD-{uuid.uuid4().hex[:10].upper()}",
                    actor_id,
                    action,
                    resource_type,
                    resource_id,
                    json.dumps(details or {}, ensure_ascii=False),
                    now_iso,
                ),
            )


db = TruthLensDatabase()
