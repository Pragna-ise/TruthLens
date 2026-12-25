"""
TruthLens 2.5 Live News Intelligence, Managed Source Registry & Continuous Processing Service
---------------------------------------------------------------------------------------------
Unified single news ingestion & processing architecture (Parts 2, 3, 4, 7 & 8):
  - DB-persisted `news_sources` registry seeded from verified public RSS/Atom feeds
    (never invents RSS URLs; supports enable/disable, safe poll intervals 60..86400s,
    ETag/Last-Modified conditional requests, and per-source health history).
  - Exact 7 health states: HEALTHY, DEGRADED, RATE_LIMITED, BLOCKED, NOT_FOUND, UNREACHABLE, DISABLED.
  - Bounded exponential backoff on HTTP 429/502/503/504 and transient timeouts.
  - Automatic continuous processing pipeline for every newly discovered or updated article:
      1. Validate URL & source, normalize content, detect language, detect duplicates & updates
      2. Extract claims, entities, dates, locations, quantities
      3. Run STRICT DATABASE-ONLY claim verification (`db_only_verification_service`)
      4. Run delayed Community Signal matching (`community_signal_service`)
      5. Persist processing state & publish real-time SSE events (`live_event_bus`)
  - Safe restart recovery for `pending` / interrupted `processing` articles.
"""

from __future__ import annotations

import hashlib
import html
import json
import logging
import re
import time
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus

import httpx

from ..core.config import settings
from ..core.security import validate_external_url
from ..db.database import TruthLensDatabase, db
from .article_emotion_service import ArticleEmotionService, article_emotion_service
from .claim_service import claim_service
from .community_signal_service import community_signal_service
from .db_only_verification_service import db_only_verification_service
from .live_event_bus import live_event_bus
from .multilingual_service import multilingual_service
from .source_validation_service import source_validation_service

logger = logging.getLogger("truthlens.live_news")

MIN_POLL_INTERVAL_SECONDS = 60
MAX_POLL_INTERVAL_SECONDS = 86400

# Curated legitimate public RSS / Atom feeds (never invented; respects upstream status honestly)
PUBLIC_RSS_PROVIDERS: List[Dict[str, Any]] = [
    {
        "id": "pib_india",
        "name": "Press Information Bureau (PIB)",
        "url": "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3",
        "language": "en",
        "category": "Politics",
        "source_category": "official_government",
        "jurisdiction": "India (National)",
    },
    {
        "id": "the_hindu_national",
        "name": "The Hindu",
        "url": "https://www.thehindu.com/news/national/feeder/default.rss",
        "language": "en",
        "category": "Politics",
        "source_category": "wire_and_journalism",
        "jurisdiction": "India (National)",
    },
    {
        "id": "indian_express",
        "name": "The Indian Express",
        "url": "https://indianexpress.com/feed/",
        "language": "en",
        "category": "Politics",
        "source_category": "wire_and_journalism",
        "jurisdiction": "India (National)",
    },
    {
        "id": "bbc_india",
        "name": "BBC News India",
        "url": "https://feeds.bbci.co.uk/news/world/asia/india/rss.xml",
        "language": "en",
        "category": "International",
        "source_category": "wire_and_journalism",
        "jurisdiction": "India / International",
    },
    {
        "id": "the_hindu_tech",
        "name": "The Hindu Technology",
        "url": "https://www.thehindu.com/sci-tech/technology/feeder/default.rss",
        "language": "en",
        "category": "Technology",
        "source_category": "wire_and_journalism",
        "jurisdiction": "Global / India",
    },
    {
        "id": "the_hindu_business",
        "name": "The Hindu Business",
        "url": "https://www.thehindu.com/business/feeder/default.rss",
        "language": "en",
        "category": "Business",
        "source_category": "wire_and_journalism",
        "jurisdiction": "India",
    },
    {
        "id": "altnews_fc",
        "name": "Alt News",
        "url": "https://www.altnews.in/feed/",
        "language": "en",
        "category": "Fact-Check",
        "source_category": "independent_fact_check",
        "jurisdiction": "India",
    },
    {
        "id": "factly_fc",
        "name": "Factly",
        "url": "https://factly.in/feed/",
        "language": "en",
        "category": "Fact-Check",
        "source_category": "independent_fact_check",
        "jurisdiction": "India",
    },
    {
        "id": "oneindia_kn",
        "name": "OneIndia Kannada",
        "url": "https://kannada.oneindia.com/rss/feeds/kannada-news-fb.xml",
        "language": "kn",
        "category": "Regional",
        "source_category": "wire_and_journalism",
        "jurisdiction": "Karnataka",
    },
    {
        "id": "vijayakarnataka_kn",
        "name": "Vijaya Karnataka",
        "url": "https://vijaykarnataka.com/rssfeedsdefault.cms",
        "language": "kn",
        "category": "Regional",
        "source_category": "wire_and_journalism",
        "jurisdiction": "Karnataka",
    },
    {
        "id": "google_news_kn",
        "name": "Google News Kannada",
        "url": "https://news.google.com/rss?hl=kn&gl=IN&ceid=IN:kn",
        "language": "kn",
        "category": "Regional",
        "source_category": "wire_and_journalism",
        "jurisdiction": "Karnataka",
    },
    # TruthLens 2.8 Verified Independent English & Kannada Public RSS Feeds (Live HTTP 200 XML Verified)
    {
        "id": "deccan_herald_nat",
        "name": "Deccan Herald",
        "url": "https://www.deccanherald.com/rss/india.rss",
        "language": "en",
        "category": "Politics",
        "source_category": "wire_and_journalism",
        "jurisdiction": "India / Karnataka",
    },
    {
        "id": "livemint",
        "name": "Mint",
        "url": "https://www.livemint.com/rss/news",
        "language": "en",
        "category": "Business",
        "source_category": "wire_and_journalism",
        "jurisdiction": "India (National)",
    },
    {
        "id": "ndtv_india",
        "name": "NDTV",
        "url": "https://feeds.feedburner.com/ndtvnews-india-news",
        "language": "en",
        "category": "Politics",
        "source_category": "wire_and_journalism",
        "jurisdiction": "India (National)",
    },
    {
        "id": "vishvas_fc",
        "name": "Vishvas News",
        "url": "https://www.vishvasnews.com/english/feed/",
        "language": "en",
        "category": "Fact-Check",
        "source_category": "independent_fact_check",
        "jurisdiction": "India",
    },
    {
        "id": "toi_blr",
        "name": "Times of India Bengaluru",
        "url": "https://timesofindia.indiatimes.com/rssfeeds/-2128833038.cms",
        "language": "en",
        "category": "Regional",
        "source_category": "wire_and_journalism",
        "jurisdiction": "Karnataka",
    },
    {
        "id": "tv9_kn_main",
        "name": "TV9 Kannada",
        "url": "https://tv9kannada.com/feed",
        "language": "kn",
        "category": "Regional",
        "source_category": "wire_and_journalism",
        "jurisdiction": "Karnataka",
    },
    {
        "id": "publictv_kn",
        "name": "Public TV Kannada",
        "url": "https://publictv.in/feed/",
        "language": "kn",
        "category": "Regional",
        "source_category": "wire_and_journalism",
        "jurisdiction": "Karnataka",
    },
    {
        "id": "vijayavani_kn",
        "name": "Vijayavani",
        "url": "https://www.vijayavani.net/feed/",
        "language": "kn",
        "category": "Regional",
        "source_category": "wire_and_journalism",
        "jurisdiction": "Karnataka",
    },
]

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_IMG_SRC_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.IGNORECASE)


def _strip_html(raw: str) -> str:
    if not raw:
        return ""
    unescaped = html.unescape(raw)
    cleaned = _HTML_TAG_RE.sub(" ", unescaped)
    return multilingual_service.normalize_text(cleaned)


def _parse_rss_date(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    txt = raw.strip()
    try:
        dt = parsedate_to_datetime(txt)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(txt.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        return txt[:32]


def _extract_thumbnail(item_el: ET.Element, description_raw: str) -> Optional[str]:
    for child in item_el:
        tag_l = child.tag.lower()
        if tag_l.endswith("content") or tag_l.endswith("thumbnail"):
            url = child.attrib.get("url")
            mtype = (child.attrib.get("type") or "").lower()
            if url and (
                not mtype
                or mtype.startswith("image/")
                or any(url.lower().split("?")[0].endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp"))
            ):
                if url.startswith(("http://", "https://")):
                    return url
        if tag_l.endswith("enclosure"):
            url = child.attrib.get("url")
            mtype = (child.attrib.get("type") or "").lower()
            if url and mtype.startswith("image/") and url.startswith(("http://", "https://")):
                return url
    m = _IMG_SRC_RE.search(description_raw or "")
    if m and m.group(1).startswith(("http://", "https://")):
        return m.group(1)
    return None


def _map_http_to_health_state(status_code: Optional[int]) -> str:
    if status_code is None or status_code == 0:
        return "UNREACHABLE"
    if status_code < 400:
        return "HEALTHY"
    if status_code == 429:
        return "RATE_LIMITED"
    if status_code == 403:
        return "BLOCKED"
    if status_code == 404:
        return "NOT_FOUND"
    return "DEGRADED"


class LiveNewsService:
    """Unified live news registry, scheduled ingestion, continuous DB-only verification & SSE broadcast."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db
        self._last_refresh_status: Dict[str, Any] = {
            "last_refresh_at": None,
            "providers_attempted": 0,
            "providers_succeeded": 0,
            "items_ingested": 0,
            "items_updated": 0,
            "feed_health_summary": {},
            "provider_details": [],
        }
        self.ensure_default_sources()

    # ------------------------------------------------------------------
    # 1. Source Registry Management (Part 2.2)
    # ------------------------------------------------------------------
    def ensure_default_sources(self) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            for p in PUBLIC_RSS_PROVIDERS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO news_sources (
                        id, name, url, language, category, source_category, jurisdiction,
                        is_active, poll_interval_seconds, health_state,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, 'HEALTHY', ?, ?)
                    """,
                    (
                        p["id"],
                        p["name"],
                        p["url"],
                        p["language"],
                        p["category"],
                        p["source_category"],
                        p["jurisdiction"],
                        settings.DEFAULT_RSS_POLL_SECONDS,
                        now_iso,
                        now_iso,
                    ),
                )

    def list_sources(self, include_history: bool = False) -> Dict[str, Any]:
        self.ensure_default_sources()
        with self.db.connection() as conn:
            rows = conn.execute("SELECT * FROM news_sources ORDER BY is_active DESC, name ASC").fetchall()
            sources = []
            health_counts: Dict[str, int] = {}
            for r in rows:
                d = dict(r)
                d["is_active"] = bool(d["is_active"])
                hs = d["health_state"] if d["is_active"] else "DISABLED"
                d["health_state"] = hs
                health_counts[hs] = health_counts.get(hs, 0) + 1
                if include_history:
                    hist = conn.execute(
                        "SELECT * FROM source_health_history WHERE source_id = ? ORDER BY attempted_at DESC LIMIT 10",
                        (d["id"],),
                    ).fetchall()
                    d["recent_history"] = [dict(h) for h in hist]
                sources.append(d)
        return {
            "total": len(sources),
            "active_count": sum(1 for s in sources if s["is_active"]),
            "health_summary": health_counts,
            "sources": sources,
        }

    def get_source(self, source_id: str) -> Optional[Dict[str, Any]]:
        self.ensure_default_sources()
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM news_sources WHERE id = ?", (source_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["is_active"] = bool(d["is_active"])
            hist = conn.execute(
                "SELECT * FROM source_health_history WHERE source_id = ? ORDER BY attempted_at DESC LIMIT 15",
                (source_id,),
            ).fetchall()
            d["recent_history"] = [dict(h) for h in hist]
        return d

    def add_source(
        self,
        name: str,
        url: str,
        language: str = "en",
        category: str = "General",
        source_category: str = "wire_and_journalism",
        jurisdiction: str = "India",
        poll_interval_seconds: int = 300,
    ) -> Dict[str, Any]:
        validate_external_url(url, resolve_dns=False)
        interval = max(MIN_POLL_INTERVAL_SECONDS, min(MAX_POLL_INTERVAL_SECONDS, int(poll_interval_seconds)))
        src_id = "SRC-" + hashlib.sha256(url.strip().encode("utf-8")).hexdigest()[:10].upper()
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            existing = conn.execute("SELECT id FROM news_sources WHERE url = ?", (url.strip(),)).fetchone()
            if existing:
                raise ValueError(f"A source with URL '{url}' already exists.")
            conn.execute(
                """
                INSERT INTO news_sources (
                    id, name, url, language, category, source_category, jurisdiction,
                    is_active, poll_interval_seconds, health_state, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, 'HEALTHY', ?, ?)
                """,
                (
                    src_id,
                    name.strip(),
                    url.strip(),
                    language.strip().lower(),
                    category.strip(),
                    source_category.strip(),
                    jurisdiction.strip(),
                    interval,
                    now_iso,
                    now_iso,
                ),
            )
        self.db.log_audit("news_source_added", "news_source", resource_id=src_id, details={"name": name, "url": url})
        return self.get_source(src_id)  # type: ignore[return-value]

    def update_source(
        self,
        source_id: str,
        is_active: Optional[bool] = None,
        poll_interval_seconds: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        src = self.get_source(source_id)
        if not src:
            return None
        new_active = src["is_active"] if is_active is None else bool(is_active)
        new_interval = src["poll_interval_seconds"]
        if poll_interval_seconds is not None:
            if poll_interval_seconds < MIN_POLL_INTERVAL_SECONDS or poll_interval_seconds > MAX_POLL_INTERVAL_SECONDS:
                raise ValueError(f"poll_interval_seconds must be between {MIN_POLL_INTERVAL_SECONDS} and {MAX_POLL_INTERVAL_SECONDS}.")
            new_interval = int(poll_interval_seconds)

        new_health = "DISABLED" if not new_active else ("HEALTHY" if src["health_state"] == "DISABLED" else src["health_state"])
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            conn.execute(
                """
                UPDATE news_sources
                SET is_active = ?, poll_interval_seconds = ?, health_state = ?, updated_at = ?
                WHERE id = ?
                """,
                (1 if new_active else 0, new_interval, new_health, now_iso, source_id),
            )
        if new_health != src["health_state"]:
            live_event_bus.publish(
                "source_health_changed",
                {"source_id": source_id, "name": src["name"], "previous_state": src["health_state"], "health_state": new_health},
                scope="public",
            )
        return self.get_source(source_id)

    def get_provider_status(self) -> Dict[str, Any]:
        listing = self.list_sources(include_history=False)
        return {
            "rss_providers_configured": listing["total"],
            "rss_providers_active": listing["active_count"],
            "rss_languages": sorted({s["language"] for s in listing["sources"]}),
            "source_health_summary": listing["health_summary"],
            "external_apis": settings.external_provider_status(),
            "last_refresh": self._last_refresh_status,
        }

    # Backwards-compatible v2.4 helper preserved for existing unit tests
    def _classify_http_health(self, status_code: int) -> str:
        if status_code == 429:
            return "degraded_rate_limited"
        if status_code == 403:
            return "blocked_upstream_403"
        if status_code == 404:
            return "not_found_upstream_404"
        return "upstream_error"

    # ------------------------------------------------------------------
    # 2. Continuous Article Ingestion & Processing Pipeline (Parts 2.3 & 7)
    # ------------------------------------------------------------------
    def _content_hash(self, title: str, summary: str) -> str:
        return hashlib.sha256(f"{title.strip()}|{summary.strip()}".encode("utf-8")).hexdigest()

    def ingest_article_record(
        self,
        item: Dict[str, Any],
        run_processing: bool = True,
    ) -> Tuple[str, str]:
        """
        Persist a single normalized article into `live_news_items` + `live_article_processing`.
        Avoids redundant writes for unchanged articles; detects updates; triggers continuous
        DB-only verification + delayed community matching + SSE notification.
        Returns (article_id, change_kind ['new' | 'updated' | 'unchanged']).
        """
        art_id = item.get("id") or ("NEWS-" + hashlib.sha256(item["source_url"].encode("utf-8")).hexdigest()[:12].upper())
        item["id"] = art_id
        c_hash = self._content_hash(item["title"], item["summary"])
        now_iso = datetime.now(timezone.utc).isoformat()

        with self.db.connection() as conn:
            prev = conn.execute("SELECT title, summary FROM live_news_items WHERE id = ?", (art_id,)).fetchone()
            prev_proc = conn.execute("SELECT content_hash, processing_status FROM live_article_processing WHERE article_id = ?", (art_id,)).fetchone()

            if prev and prev_proc and prev_proc["content_hash"] == c_hash and prev_proc["processing_status"] == "completed":
                return art_id, "unchanged"

            change_kind = "updated" if prev else "new"
            conn.execute(
                """
                INSERT INTO live_news_items (
                    id, provider_id, publisher, title, summary, source_url, thumbnail_url,
                    language, category, source_category, jurisdiction, published_at,
                    retrieved_at, entities_json, emotion_summary_json,
                    verification_status, investigation_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title,
                    summary=excluded.summary,
                    thumbnail_url=COALESCE(excluded.thumbnail_url, live_news_items.thumbnail_url),
                    published_at=COALESCE(excluded.published_at, live_news_items.published_at),
                    retrieved_at=excluded.retrieved_at,
                    entities_json=excluded.entities_json,
                    emotion_summary_json=excluded.emotion_summary_json
                """,
                (
                    art_id,
                    item.get("provider_id", "manual"),
                    item["publisher"],
                    item["title"],
                    item["summary"],
                    item["source_url"],
                    item.get("thumbnail_url"),
                    item.get("language", "en"),
                    item.get("category", "General"),
                    item.get("source_category", "wire_and_journalism"),
                    item.get("jurisdiction", "India"),
                    item.get("published_at"),
                    item.get("retrieved_at") or now_iso,
                    json.dumps(item.get("entities") or claim_service.extract_entities(f"{item['title']}. {item['summary']}"), ensure_ascii=False),
                    json.dumps(item.get("emotion_summary") or {}, ensure_ascii=False),
                    item.get("verification_status", "PENDING_DB_VERIFICATION"),
                ),
            )
            conn.execute(
                """
                INSERT INTO live_article_processing (
                    article_id, processing_status, attempts, content_hash, updated_at
                ) VALUES (?, 'pending', 0, ?, ?)
                ON CONFLICT(article_id) DO UPDATE SET
                    processing_status='pending',
                    content_hash=excluded.content_hash,
                    updated_at=excluded.updated_at
                """,
                (art_id, c_hash, now_iso),
            )

        live_event_bus.publish(
            "article_ingested" if change_kind == "new" else "article_updated",
            {
                "article_id": art_id,
                "publisher": item["publisher"],
                "title": item["title"],
                "language": item.get("language", "en"),
                "category": item.get("category", "General"),
                "published_at": item.get("published_at"),
                "retrieved_at": item.get("retrieved_at") or now_iso,
            },
            scope="public",
        )

        # Register idempotent pending emotion record immediately (never delays article display!)
        art_emo_svc = ArticleEmotionService(database=self.db)
        art_emo_svc.ensure_pending_record(art_id, language=item.get("language", "en"), modality="textual")

        if run_processing:
            self.process_article(art_id)
            art_emo_svc.queue_article_emotion_async(art_id, force=(change_kind == "updated"))
        return art_id, change_kind

    def process_article(self, article_id: str) -> Optional[Dict[str, Any]]:
        """
        Execute the continuous automatic processing workflow on a stored article:
          - Strict Database-Only Claim Verification (zero external search!)
          - Delayed Community Signal Matching (`COMMUNITY_REPORT_TO_NEWS_MATCH`)
          - Persist results & publish `article_verified` SSE event
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM live_news_items WHERE id = ?", (article_id,)).fetchone()
            if not row:
                return None
            conn.execute(
                """
                INSERT INTO live_article_processing (article_id, processing_status, attempts, updated_at)
                VALUES (?, 'processing', 1, ?)
                ON CONFLICT(article_id) DO UPDATE SET
                    processing_status='processing',
                    attempts=live_article_processing.attempts + 1,
                    updated_at=excluded.updated_at
                """,
                (article_id, now_iso),
            )

        try:
            # 1. Strict database-only verification (uses live_news_items ONLY)
            db_only_verification_service.db = self.db
            verif = db_only_verification_service.verify_article_from_database(article_id)
            if not verif:
                return None

            # 2. Delayed Community Signal matching against stored anonymous reports
            community_signal_service.db = self.db
            comm_matches = community_signal_service.match_article_against_community_reports(article_id)

            done_iso = datetime.now(timezone.utc).isoformat()
            with self.db.connection() as conn:
                conn.execute(
                    """
                    UPDATE live_article_processing
                    SET processing_status = 'completed',
                        last_error = NULL,
                        claims_json = ?,
                        db_verification_verdict = ?,
                        db_verification_json = ?,
                        community_matches_count = ?,
                        processed_at = ?,
                        updated_at = ?
                    WHERE article_id = ?
                    """,
                    (
                        json.dumps([{"index": c["claim_index"], "text": c["text"], "verdict": c["verdict"]} for c in verif["claims"]], ensure_ascii=False),
                        verif["overall_verdict"],
                        json.dumps(verif, ensure_ascii=False),
                        len(comm_matches),
                        done_iso,
                        done_iso,
                        article_id,
                    ),
                )
                conn.execute(
                    "UPDATE live_news_items SET verification_status = ? WHERE id = ?",
                    (verif["overall_verdict"], article_id),
                )

            live_event_bus.publish(
                "article_verified",
                {
                    "article_id": article_id,
                    "overall_verdict": verif["overall_verdict"],
                    "compared_database_articles_count": verif["compared_database_articles_count"],
                    "supporting_count": len(verif["supporting_database_reports"]),
                    "contradicting_count": len(verif["contradicting_database_reports"]),
                    "verified_at": done_iso,
                },
                scope="public",
            )
            return {
                "article_id": article_id,
                "processing_status": "completed",
                "db_verification": verif,
                "community_matches_created": len(comm_matches),
            }
        except Exception as exc:
            err_iso = datetime.now(timezone.utc).isoformat()
            logger.warning("Article processing failed for %s: %s", article_id, type(exc).__name__)
            with self.db.connection() as conn:
                conn.execute(
                    """
                    UPDATE live_article_processing
                    SET processing_status = 'failed', last_error = ?, updated_at = ?
                    WHERE article_id = ?
                    """,
                    (f"{type(exc).__name__}: {str(exc)[:180]}", err_iso, article_id),
                )
            return {"article_id": article_id, "processing_status": "failed", "error": type(exc).__name__}

    def recover_unfinished_articles(self, max_batch: int = 25) -> Dict[str, Any]:
        """Restart recovery: resume any `pending`, interrupted `processing`, or retryable `failed` (<3 attempts) articles."""
        with self.db.connection() as conn:
            # Also pick up legacy live_news_items without a processing row
            missing = conn.execute(
                """
                SELECT n.id FROM live_news_items n
                LEFT JOIN live_article_processing p ON p.article_id = n.id
                WHERE p.article_id IS NULL
                ORDER BY n.retrieved_at DESC LIMIT ?
                """,
                (max_batch,),
            ).fetchall()
            pending = conn.execute(
                """
                SELECT article_id AS id FROM live_article_processing
                WHERE processing_status IN ('pending', 'processing')
                   OR (processing_status = 'failed' AND attempts < 3)
                ORDER BY updated_at ASC LIMIT ?
                """,
                (max_batch,),
            ).fetchall()

        ids = [r["id"] for r in pending] + [r["id"] for r in missing]
        seen = set()
        recovered = 0
        failed = 0
        for aid in ids[:max_batch]:
            if aid in seen:
                continue
            seen.add(aid)
            res = self.process_article(aid)
            if res and res.get("processing_status") == "completed":
                recovered += 1
            else:
                failed += 1
        return {"checked": len(seen), "recovered_completed": recovered, "failed": failed}

    # ------------------------------------------------------------------
    # 3. Single-Source Poll with Conditional Headers & Health Recording
    # ------------------------------------------------------------------
    def poll_single_source(self, source: Dict[str, Any], max_items: int = 8, run_processing: bool = True) -> Dict[str, Any]:
        t0 = time.perf_counter()
        url = source["url"]
        prev_state = source.get("health_state", "HEALTHY")
        now_iso = datetime.now(timezone.utc).isoformat()
        max_attempts = 3
        attempts_made = 0
        last_status_code: Optional[int] = None
        last_error: Optional[str] = None
        new_etag = source.get("etag")
        new_last_mod = source.get("last_modified")

        if not source.get("is_active", True):
            return {"provider": source["id"], "name": source["name"], "status": "disabled", "health_state": "DISABLED", "items_new": 0, "items_updated": 0}

        try:
            validate_external_url(url, resolve_dns=True)
            headers = {"User-Agent": "TruthLens-Intelligence/2.5 (+https://truthlens.local)"}
            if source.get("etag"):
                headers["If-None-Match"] = source["etag"]
            if source.get("last_modified"):
                headers["If-Modified-Since"] = source["last_modified"]

            resp = None
            from urllib.parse import urljoin

            with httpx.Client(timeout=7.0, follow_redirects=False) as client:
                for attempt in range(1, max_attempts + 1):
                    attempts_made = attempt
                    try:
                        cur_url = url
                        for _ in range(4):
                            resp = client.get(cur_url, headers=headers)
                            if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                                next_url = urljoin(cur_url, resp.headers["location"])
                                cur_url = validate_external_url(next_url, resolve_dns=True)
                                continue
                            break
                        last_status_code = resp.status_code if resp is not None else 0
                        if resp is not None and resp.status_code in (429, 502, 503, 504) and attempt < max_attempts:
                            retry_after = resp.headers.get("Retry-After")
                            delay = min(2.0, float(retry_after)) if (retry_after and retry_after.isdigit()) else min(2.0, 0.4 * (2 ** (attempt - 1)))
                            time.sleep(delay)
                            continue
                        break
                    except (httpx.TimeoutException, httpx.ConnectError) as exc:
                        last_error = type(exc).__name__
                        if attempt < max_attempts:
                            time.sleep(min(1.5, 0.35 * attempt))
                            continue
                        raise

            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            if resp is None:
                raise RuntimeError("No HTTP response")

            if resp.status_code == 304:
                self._record_source_poll(source["id"], prev_state, "HEALTHY", 304, 0, 0, None, latency_ms, now_iso, new_etag, new_last_mod)
                return {
                    "provider": source["id"],
                    "name": source["name"],
                    "language": source["language"],
                    "status": "ok",
                    "health_state": "HEALTHY",
                    "http_status": 304,
                    "attempts": attempts_made,
                    "items_new": 0,
                    "items_updated": 0,
                    "not_modified": True,
                }

            if resp.status_code >= 400:
                h_state = _map_http_to_health_state(resp.status_code)
                err_msg = f"HTTP {resp.status_code}"
                self._record_source_poll(source["id"], prev_state, h_state, resp.status_code, 0, 0, err_msg, latency_ms, now_iso, new_etag, new_last_mod)
                return {
                    "provider": source["id"],
                    "name": source["name"],
                    "language": source["language"],
                    "status": "error",
                    "health_state": h_state,
                    "feed_health": self._classify_http_health(resp.status_code),
                    "http_status": resp.status_code,
                    "attempts": attempts_made,
                    "items_new": 0,
                    "items_updated": 0,
                    "error": err_msg,
                }

            new_etag = resp.headers.get("ETag") or new_etag
            new_last_mod = resp.headers.get("Last-Modified") or new_last_mod
            root = ET.fromstring(resp.content)
            raw_items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")

            new_cnt = 0
            upd_cnt = 0
            seen_sigs: set = set()
            from .emotion_service import emotion_service

            for el in raw_items[:max_items]:
                title_el = el.find("title")
                if title_el is None:
                    title_el = el.find("{http://www.w3.org/2005/Atom}title")
                link_el = el.find("link")
                if link_el is None:
                    link_el = el.find("{http://www.w3.org/2005/Atom}link")
                desc_el = el.find("description")
                if desc_el is None:
                    desc_el = el.find("{http://www.w3.org/2005/Atom}summary")
                pub_el = el.find("pubDate")
                if pub_el is None:
                    pub_el = el.find("{http://www.w3.org/2005/Atom}updated")

                title = _strip_html(title_el.text if title_el is not None and title_el.text else "")
                link = (link_el.text or link_el.attrib.get("href") or "").strip() if link_el is not None else ""
                desc_raw = desc_el.text if desc_el is not None and desc_el.text else ""
                summary = _strip_html(desc_raw)[:500]
                pub_iso = _parse_rss_date(pub_el.text if pub_el is not None else None)
                thumb = _extract_thumbnail(el, desc_raw)
                if not title or not link or not link.startswith(("http://", "https://")):
                    continue

                sig = re.sub(r"[^a-z0-9\u0C80-\u0CFF]+", "", title.lower())[:70]
                if sig and sig in seen_sigs:
                    continue
                if sig:
                    seen_sigs.add(sig)

                det_lang = multilingual_service.detect_language(f"{title} {summary}")
                lang_code = "kn" if (source["language"] == "kn" and det_lang["code"] in ("kn", "mixed")) else (
                    det_lang["code"] if det_lang["code"] in ("en", "kn", "mixed") else source["language"]
                )
                emo = emotion_service.analyze_text_emotion(f"{title}. {summary}")
                item_dict = {
                    "provider_id": source["id"],
                    "publisher": source["name"],
                    "title": title,
                    "summary": summary or title,
                    "source_url": link,
                    "thumbnail_url": thumb,
                    "language": lang_code,
                    "category": source["category"],
                    "source_category": source["source_category"],
                    "jurisdiction": source.get("jurisdiction"),
                    "published_at": pub_iso,
                    "retrieved_at": now_iso,
                    "entities": claim_service.extract_entities(f"{title}. {summary}"),
                    "emotion_summary": {"dominant_emotion": emo["dominant_emotion"], "scores": emo["distribution"]},
                }
                _, kind = self.ingest_article_record(item_dict, run_processing=run_processing)
                if kind == "new":
                    new_cnt += 1
                elif kind == "updated":
                    upd_cnt += 1

            self._record_source_poll(source["id"], prev_state, "HEALTHY", resp.status_code, new_cnt, upd_cnt, None, latency_ms, now_iso, new_etag, new_last_mod)
            return {
                "provider": source["id"],
                "name": source["name"],
                "language": source["language"],
                "status": "ok",
                "health_state": "HEALTHY",
                "http_status": resp.status_code,
                "attempts": attempts_made,
                "items_new": new_cnt,
                "items_updated": upd_cnt,
                "count": new_cnt + upd_cnt,
            }
        except Exception as exc:
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            err_str = f"{type(exc).__name__}"
            self._record_source_poll(source["id"], prev_state, "UNREACHABLE", last_status_code, 0, 0, err_str, latency_ms, now_iso, new_etag, new_last_mod)
            return {
                "provider": source["id"],
                "name": source["name"],
                "language": source["language"],
                "status": "unavailable",
                "health_state": "UNREACHABLE",
                "http_status": last_status_code,
                "attempts": max(1, attempts_made),
                "items_new": 0,
                "items_updated": 0,
                "error": err_str,
            }

    def _record_source_poll(
        self,
        source_id: str,
        prev_state: str,
        new_state: str,
        http_status: Optional[int],
        items_new: int,
        items_updated: int,
        error_detail: Optional[str],
        latency_ms: float,
        now_iso: str,
        etag: Optional[str],
        last_modified: Optional[str],
    ) -> None:
        is_ok = new_state == "HEALTHY"
        with self.db.connection() as conn:
            conn.execute(
                """
                UPDATE news_sources
                SET health_state = ?,
                    last_attempted_at = ?,
                    last_succeeded_at = CASE WHEN ? THEN ? ELSE last_succeeded_at END,
                    articles_retrieved_total = articles_retrieved_total + ?,
                    consecutive_failures = CASE WHEN ? THEN 0 ELSE consecutive_failures + 1 END,
                    last_http_status = ?,
                    last_error = ?,
                    etag = COALESCE(?, etag),
                    last_modified = COALESCE(?, last_modified),
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    new_state, now_iso,
                    1 if is_ok else 0, now_iso,
                    items_new,
                    1 if is_ok else 0,
                    http_status, error_detail,
                    etag, last_modified,
                    now_iso, source_id,
                ),
            )
            conn.execute(
                """
                INSERT INTO source_health_history (
                    id, source_id, attempted_at, health_state, http_status,
                    articles_new, articles_updated, error_detail, latency_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"SHIST-{uuid.uuid4().hex[:10].upper()}",
                    source_id, now_iso, new_state, http_status,
                    items_new, items_updated, error_detail, latency_ms,
                ),
            )

        if new_state != prev_state:
            live_event_bus.publish(
                "source_health_changed",
                {
                    "source_id": source_id,
                    "previous_state": prev_state,
                    "health_state": new_state,
                    "http_status": http_status,
                    "error": error_detail,
                    "at": now_iso,
                },
                scope="public",
            )

    def refresh_live_feeds(
        self,
        max_per_provider: int = 6,
        only_due: bool = False,
        run_processing: bool = True,
    ) -> Dict[str, Any]:
        """Poll active managed RSS sources (all or only those due by `poll_interval_seconds`)."""
        self.ensure_default_sources()
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        listing = self.list_sources(include_history=False)

        provider_results: List[Dict[str, Any]] = []
        total_new = 0
        total_upd = 0
        for src in listing["sources"]:
            if not src["is_active"]:
                continue
            if only_due and src.get("last_attempted_at"):
                try:
                    last_dt = datetime.fromisoformat(src["last_attempted_at"].replace("Z", "+00:00"))
                    if (now - last_dt).total_seconds() < src["poll_interval_seconds"]:
                        continue
                except Exception:
                    pass
            res = self.poll_single_source(src, max_items=max_per_provider, run_processing=run_processing)
            provider_results.append(res)
            total_new += int(res.get("items_new", 0))
            total_upd += int(res.get("items_updated", 0))

        succeeded = sum(1 for r in provider_results if r["status"] == "ok")
        health_counts: Dict[str, int] = {}
        for r in provider_results:
            hs = r.get("health_state", "UNREACHABLE")
            health_counts[hs] = health_counts.get(hs, 0) + 1

        status_report = {
            "last_refresh_at": now_iso,
            "providers_attempted": len(provider_results),
            "providers_succeeded": succeeded,
            "items_ingested": total_new,
            "items_updated": total_upd,
            "connectivity_status": "live" if succeeded > 0 else ("idle_no_sources_due" if len(provider_results) == 0 else "external_search_unavailable"),
            "feed_health_summary": health_counts,
            "provider_details": provider_results,
        }
        self._last_refresh_status = status_report
        self.db.log_audit(
            "live_news_refreshed",
            "live_news",
            details={"attempted": len(provider_results), "succeeded": succeeded, "new": total_new, "updated": total_upd},
        )
        return status_report

    # ------------------------------------------------------------------
    # 4. Query News Feed, Processing Stats & Verification Details
    # ------------------------------------------------------------------
    def get_processing_counts(self) -> Dict[str, int]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT processing_status, COUNT(*) AS c FROM live_article_processing GROUP BY processing_status"
            ).fetchall()
            total_news = conn.execute("SELECT COUNT(*) AS c FROM live_news_items").fetchone()["c"]
        counts = {"pending": 0, "processing": 0, "completed": 0, "failed": 0, "total_articles": int(total_news)}
        for r in rows:
            counts[r["processing_status"]] = int(r["c"])
        return counts

    def list_news(
        self,
        language: Optional[str] = None,
        category: Optional[str] = None,
        emotion: Optional[str] = None,
        search: Optional[str] = None,
        time_window: str = "all",
        sort_by: str = "published_at",
        page: int = 1,
        page_size: int = 24,
    ) -> Dict[str, Any]:
        page = max(1, page)
        page_size = max(1, min(100, page_size))
        offset = (page - 1) * page_size

        clauses: List[str] = []
        params: List[Any] = []
        emo_join = ""
        if language and language.lower() != "all":
            lang_l = language.lower()
            if lang_l == "kn":
                clauses.append("n.language IN ('kn', 'mixed')")
            else:
                clauses.append("n.language = ?")
                params.append(lang_l)
        if category and category.lower() != "all":
            clauses.append("LOWER(n.category) = ?")
            params.append(category.lower())
        if emotion and emotion.lower() != "all":
            emo_join = "INNER JOIN article_emotion_analyses ae_flt ON ae_flt.article_id = n.id AND ae_flt.modality = 'textual'"
            clauses.append("ae_flt.analysis_status = 'completed' AND (LOWER(ae_flt.dominant_emotion) = ? OR LOWER(ae_flt.detected_emotions_json) LIKE ?)")
            e_low = emotion.strip().lower()
            params.extend([e_low, f'%"{e_low}"%'])
        if search and search.strip():
            like = f"%{search.strip().lower()}%"
            clauses.append("(LOWER(n.title) LIKE ? OR LOWER(n.summary) LIKE ? OR LOWER(n.publisher) LIKE ?)")
            params.extend([like, like, like])
        if time_window in ("1h", "24h", "7d"):
            hours = {"1h": 1, "24h": 24, "7d": 168}[time_window]
            cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
            clauses.append("COALESCE(n.published_at, n.retrieved_at) >= ?")
            params.append(cutoff)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order_col = "COALESCE(n.published_at, n.retrieved_at) DESC, n.retrieved_at DESC" if sort_by == "published_at" else "n.retrieved_at DESC"

        now_ts = time.time()
        with self.db.connection() as conn:
            total = conn.execute(f"SELECT COUNT(*) AS c FROM live_news_items n {emo_join} {where_sql}", tuple(params)).fetchone()["c"]
            rows = conn.execute(
                f"""
                SELECT n.*,
                       p.processing_status,
                       p.db_verification_verdict,
                       p.db_verification_json,
                       p.community_matches_count,
                       p.processed_at
                FROM live_news_items n
                {emo_join}
                LEFT JOIN live_article_processing p ON p.article_id = n.id
                {where_sql}
                ORDER BY {order_col}
                LIMIT ? OFFSET ?
                """,
                tuple(params + [page_size, offset]),
            ).fetchall()

        batch_emotions = ArticleEmotionService(database=self.db).get_batch_article_emotions([r["id"] for r in rows])

        items = []
        for r in rows:
            d = dict(r)
            d["entities"] = json.loads(d.pop("entities_json", "{}"))
            d["emotion_summary"] = json.loads(d.pop("emotion_summary_json", "{}"))
            d["article_emotion"] = batch_emotions.get(d["id"])
            raw_verif = d.pop("db_verification_json", None)
            if raw_verif:
                parsed_v = json.loads(raw_verif)
                d["db_verification_summary"] = {
                    "overall_verdict": parsed_v.get("overall_verdict"),
                    "explanation": parsed_v.get("explanation"),
                    "supporting_count": len(parsed_v.get("supporting_database_reports") or []),
                    "contradicting_count": len(parsed_v.get("contradicting_database_reports") or []),
                    "compared_database_articles_count": parsed_v.get("compared_database_articles_count", 0),
                    "independent_sources": parsed_v.get("independent_corroborating_or_refuting_sources", 0),
                }
            else:
                d["db_verification_summary"] = None
            d["processing_status"] = d.get("processing_status") or "pending"
            d["community_matches_count"] = int(d.get("community_matches_count") or 0)

            freshness = "cached_historical"
            try:
                ret_dt = datetime.fromisoformat(d["retrieved_at"].replace("Z", "+00:00"))
                if (now_ts - ret_dt.timestamp()) <= 7200:
                    freshness = "recent_retrieved"
            except Exception:
                pass
            d["freshness_status"] = freshness
            items.append(d)

        return {
            "items": items,
            "total": int(total),
            "page": page,
            "page_size": page_size,
            "processing_counts": self.get_processing_counts(),
            "refresh_status": self._last_refresh_status,
            "provider_status": self.get_provider_status(),
            "live_stream_status": live_event_bus.get_status(),
        }

    def get_news_item(self, news_id: str) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT n.*, p.processing_status, p.db_verification_verdict, p.db_verification_json,
                       p.community_matches_count, p.processed_at
                FROM live_news_items n
                LEFT JOIN live_article_processing p ON p.article_id = n.id
                WHERE n.id = ?
                """,
                (news_id,),
            ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["entities"] = json.loads(d.pop("entities_json", "{}"))
        d["emotion_summary"] = json.loads(d.pop("emotion_summary_json", "{}"))
        raw_verif = d.pop("db_verification_json", None)
        d["db_verification"] = json.loads(raw_verif) if raw_verif else None
        d["processing_status"] = d.get("processing_status") or "pending"
        return d

    def link_news_investigation(self, news_id: str, investigation_id: str, verdict: str) -> None:
        with self.db.connection() as conn:
            conn.execute(
                "UPDATE live_news_items SET verification_status = ?, investigation_id = ? WHERE id = ?",
                (verdict, investigation_id, news_id),
            )

    def fetch_google_factcheck(self, query: str) -> Dict[str, Any]:
        """Optional external Google Fact Check Tools API (used ONLY by explicit claim verify, NEVER by strict DB-only news verification)."""
        if not settings.GOOGLE_FACTCHECK_API_KEY:
            return {
                "provider": "google_factcheck_api",
                "status": "unconfigured",
                "passages": [],
                "reason": "GOOGLE_FACTCHECK_API_KEY is not configured in backend/.env.",
            }
        try:
            url = (
                "https://factchecktools.googleapis.com/v1alpha1/claims:search"
                f"?query={quote_plus(query)}&pageSize=5&key={quote_plus(settings.GOOGLE_FACTCHECK_API_KEY)}"
            )
            with httpx.Client(timeout=8.0) as client:
                resp = client.get(url)
            if resp.status_code >= 400:
                return {"provider": "google_factcheck_api", "status": "error", "passages": [], "reason": f"HTTP {resp.status_code}"}
            data = resp.json()
            now_iso = datetime.now(timezone.utc).isoformat()
            passages = []
            for idx, clm in enumerate(data.get("claims") or []):
                for r_idx, rev in enumerate(clm.get("claimReview") or []):
                    pub_name = (rev.get("publisher") or {}).get("name") or "Fact-Checker"
                    src_url = rev.get("url")
                    src_info = source_validation_service.classify_source(pub_name, src_url, "independent_fact_check")
                    passages.append(
                        {
                            "passage_id": f"GFC-{hashlib.sha256((src_url or str(idx)).encode()).hexdigest()[:10].upper()}",
                            "publisher": pub_name,
                            "source_url": src_url,
                            "publication_date": rev.get("reviewDate") or clm.get("claimDate"),
                            "retrieval_date": now_iso,
                            "author": None,
                            "source_category": src_info["source_category"],
                            "category_label": src_info["category_label"],
                            "source_priority": src_info["priority_rank"],
                            "source_weight": src_info["base_weight"],
                            "source_caveat": src_info["source_caveat"],
                            "jurisdiction": "External Fact-Check",
                            "language": rev.get("languageCode", "en"),
                            "evaluated_claim": clm.get("text"),
                            "excerpt": rev.get("title") or clm.get("text", ""),
                            "recorded_verdict": rev.get("textualRating"),
                            "document_ref": f"google_factcheck:{idx}:{r_idx}",
                            "related_event": None,
                            "origin_channel": "live_external_api",
                        }
                    )
            return {"provider": "google_factcheck_api", "status": "ok", "passages": passages}
        except Exception as exc:
            return {"provider": "google_factcheck_api", "status": "unavailable", "passages": [], "reason": type(exc).__name__}

    def search_external_evidence(self, claim_text: str, max_results: int = 5) -> Dict[str, Any]:
        """Used by interactive /verify/claim; strict DB-only news verification NEVER calls this."""
        passages: List[Dict[str, Any]] = []
        provider_notes: List[Dict[str, Any]] = []
        gfc = self.fetch_google_factcheck(claim_text)
        provider_notes.append({"provider": "google_factcheck_api", "status": gfc["status"], "reason": gfc.get("reason")})
        if gfc["status"] == "ok":
            passages.extend(gfc["passages"])

        q_tokens, _ = multilingual_service.expand_cross_lingual_terms(claim_text)
        q_set = {t for t in q_tokens if len(t) >= 3}
        rss_matches = 0
        if q_set:
            with self.db.connection() as conn:
                rows = conn.execute("SELECT * FROM live_news_items ORDER BY retrieved_at DESC LIMIT 200").fetchall()
            for r in rows:
                d = dict(r)
                doc_tokens, _ = multilingual_service.expand_cross_lingual_terms(f"{d['title']} {d['summary']}")
                if len(q_set & set(doc_tokens)) >= 2:
                    src_info = source_validation_service.classify_source(d["publisher"], d["source_url"], d["source_category"])
                    passages.append(
                        {
                            "passage_id": d["id"],
                            "publisher": d["publisher"],
                            "source_url": d["source_url"],
                            "publication_date": d["published_at"],
                            "retrieval_date": d["retrieved_at"],
                            "author": None,
                            "source_category": src_info["source_category"],
                            "category_label": src_info["category_label"],
                            "source_priority": src_info["priority_rank"],
                            "source_weight": src_info["base_weight"],
                            "source_caveat": src_info["source_caveat"],
                            "jurisdiction": d["jurisdiction"],
                            "language": d["language"],
                            "evaluated_claim": d["title"],
                            "excerpt": f"{d['title']}. {d['summary']}"[:600],
                            "recorded_verdict": "LIVE_NEWS_ARTICLE" if d["source_category"] != "independent_fact_check" else "EXTERNAL_FACT_CHECK",
                            "document_ref": d["id"],
                            "related_event": d["category"],
                            "origin_channel": "ingested_rss_news",
                        }
                    )
                    rss_matches += 1
                    if rss_matches >= max_results:
                        break

        live_api_ok = any(p["status"] == "ok" for p in provider_notes)
        ext_status = "live_external_api_active" if live_api_ok else ("cached_rss_evidence_included" if rss_matches > 0 else "external_search_unavailable")
        return {
            "external_search_status": ext_status,
            "passages": passages[:max_results],
            "providers": provider_notes,
            "rss_corpus_checked": True,
        }


live_news_service = LiveNewsService()
