"""
TruthLens 2.1 Intelligence Overview Dashboard Telemetry Endpoint
---------------------------------------------------------------
Returns ONLY genuine metrics queried from the relational database and live news cache.
Every response includes an explicit `updated_at` timestamp — zero fabricated counters.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter

from ....db.database import db
from ....services.evidence_retrieval_service import evidence_retrieval_service
from ....services.live_news_service import live_news_service

router = APIRouter()


@router.get("/dashboard/overview", summary="Real-time analytics across investigations, news, emotion, and deepfake history")
def get_dashboard_overview() -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    with db.connection() as conn:
        inv_total = conn.execute("SELECT COUNT(*) AS c FROM investigations").fetchone()["c"]
        verdict_dist = [
            {"name": r["overall_verdict"], "value": int(r["c"])}
            for r in conn.execute(
                "SELECT overall_verdict, COUNT(*) AS c FROM investigations GROUP BY overall_verdict ORDER BY c DESC"
            ).fetchall()
        ]
        inv_by_lang = [
            {"name": r["detected_language"].upper(), "value": int(r["c"])}
            for r in conn.execute(
                "SELECT detected_language, COUNT(*) AS c FROM investigations GROUP BY detected_language"
            ).fetchall()
        ]
        news_total = conn.execute("SELECT COUNT(*) AS c FROM live_news_items").fetchone()["c"]
        news_by_lang = [
            {"name": r["language"].upper(), "value": int(r["c"])}
            for r in conn.execute(
                "SELECT language, COUNT(*) AS c FROM live_news_items GROUP BY language"
            ).fetchall()
        ]
        news_by_cat = [
            {"name": r["category"], "value": int(r["c"])}
            for r in conn.execute(
                "SELECT category, COUNT(*) AS c FROM live_news_items GROUP BY category ORDER BY c DESC"
            ).fetchall()
        ]
        awaiting_verification = conn.execute(
            "SELECT COUNT(*) AS c FROM live_news_items WHERE verification_status = 'UNVERIFIED_FEED_ITEM'"
        ).fetchone()["c"]
        emotion_dist = [
            {"name": r["dominant_emotion"], "value": int(r["c"])}
            for r in conn.execute(
                "SELECT dominant_emotion, COUNT(*) AS c FROM emotion_analyses GROUP BY dominant_emotion ORDER BY c DESC"
            ).fetchall()
        ]
        emotion_total = conn.execute("SELECT COUNT(*) AS c FROM emotion_analyses").fetchone()["c"]
        deepfake_total = conn.execute("SELECT COUNT(*) AS c FROM deepfake_analyses").fetchone()["c"]
        deepfake_dist = [
            {"name": r["verdict"], "value": int(r["c"])}
            for r in conn.execute(
                "SELECT verdict, COUNT(*) AS c FROM deepfake_analyses GROUP BY verdict ORDER BY c DESC"
            ).fetchall()
        ]
        reports_total = conn.execute("SELECT COUNT(*) AS c FROM reports").fetchone()["c"]
        community_total = conn.execute("SELECT COUNT(*) AS c FROM community_reports WHERE is_deleted = 0").fetchone()["c"]
        community_matches_total = conn.execute("SELECT COUNT(*) AS c FROM community_news_matches").fetchone()["c"]
        dna_traces_total = conn.execute("SELECT COUNT(*) AS c FROM narrative_investigations WHERE mode = 'information_dna'").fetchone()["c"]
        completed_db_verifs = conn.execute(
            "SELECT COUNT(*) AS c FROM live_article_processing WHERE processing_status = 'completed'"
        ).fetchone()["c"]
        activity_by_day = [
            {"date": r["day"], "investigations": int(r["c"])}
            for r in conn.execute(
                "SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS c FROM investigations GROUP BY day ORDER BY day ASC LIMIT 14"
            ).fetchall()
        ]

    return {
        "updated_at": now_iso,
        "counters": {
            "total_investigations": int(inv_total),
            "total_news_ingested": int(news_total),
            "news_awaiting_verification": int(awaiting_verification),
            "completed_db_verifications": int(completed_db_verifs),
            "verified_evidence_corpus": len(evidence_retrieval_service.corpus),
            "total_community_reports": int(community_total),
            "total_community_matches": int(community_matches_total),
            "total_dna_traces": int(dna_traces_total),
            "total_emotion_analyses": int(emotion_total),
            "total_deepfake_analyses": int(deepfake_total),
            "total_reports": int(reports_total),
        },
        "charts": {
            "verdict_distribution": verdict_dist,
            "investigations_by_language": inv_by_lang,
            "news_by_language": news_by_lang,
            "news_by_category": news_by_cat,
            "emotion_distribution": emotion_dist,
            "deepfake_outcomes": deepfake_dist,
            "activity_over_time": activity_by_day,
        },
        "live_news_status": live_news_service.get_provider_status(),
    }
