"""
TruthLens 2.7 Unified Evidence Explorer & Shared Evidence Intelligence Service
------------------------------------------------------------------------------
Connects the three distinct information streams without ever conflating them:
  1. `published_news`   — Verbatim excerpts from stored `live_news_items` & `investigations`
  2. `community_leads`  — Strictly unverified anonymous community matches (privacy-safe,
                          never labeled as verified news evidence, zero private metadata)
  3. `provenance`       — Information DNA origin & dependency metadata (explicitly NOT proof of truth)
  4. `reference_archive`— Curated primary-source reference records from local verified archive

NON-NEGOTIABLE INTEGRITY RULES:
  - Never fabricates evidence excerpts, URLs, or publication timestamps.
  - Never treats database presence as proof of factual verification.
  - Never counts syndicated or duplicate articles as independent confirmation.
  - Strictly separates published news, community leads, contextual coverage, and provenance metadata.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from typing import Any, Dict, List, Optional, Set

from ..db.database import TruthLensDatabase, db
from .evidence_retrieval_service import evidence_retrieval_service
from .source_diversity_service import classify_parent_organization


def _stable_ev_id(prefix: str, key: str) -> str:
    return f"{prefix}-{hashlib.sha256(key.encode('utf-8')).hexdigest()[:10].upper()}"


def _normalize_classification(raw_stance: str, overall_verdict: str = "") -> str:
    s = (raw_stance or "").strip().lower()
    if s in ("supports", "supporting", "support"):
        return "supporting"
    if s in ("contradicts", "contradicting", "contradict", "refutes"):
        return "contradicting"
    if s in ("mixed", "conflicting") or "MIXED" in (overall_verdict or "").upper():
        return "mixed"
    return "contextual"


class EvidenceExplorerService:
    """Unified, transparent, multi-stream evidence inspection service."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db

    def _collect_all_records(self, max_articles: int = 250) -> Dict[str, Any]:
        records: List[Dict[str, Any]] = []
        dna_by_news_id: Dict[str, List[str]] = {}
        comm_matches_by_news_id: Dict[str, int] = {}

        with self.db.connection() as conn:
            # Map Information DNA traces linked to live_news_items
            dna_rows = conn.execute(
                """
                SELECT id, title, status, summary_json, full_payload_json, created_at
                FROM narrative_investigations
                WHERE mode = 'information_dna' AND user_id IS NULL
                ORDER BY created_at DESC LIMIT 60
                """
            ).fetchall()

            dna_art_rows = conn.execute(
                "SELECT investigation_id, live_news_id FROM narrative_articles WHERE live_news_id IS NOT NULL"
            ).fetchall()
            for r in dna_art_rows:
                dna_by_news_id.setdefault(r["live_news_id"], [])
                if r["investigation_id"] not in dna_by_news_id[r["live_news_id"]]:
                    dna_by_news_id[r["live_news_id"]].append(r["investigation_id"])

            # Count community leads linked per article (strictly separated metadata)
            cm_counts = conn.execute(
                "SELECT article_id, COUNT(*) AS c FROM community_news_matches GROUP BY article_id"
            ).fetchall()
            for r in cm_counts:
                comm_matches_by_news_id[r["article_id"]] = int(r["c"])

            # 1. Stream A: Published News Evidence from DB-Only Verification (`live_article_processing`)
            proc_rows = conn.execute(
                """
                SELECT p.article_id, p.db_verification_verdict, p.db_verification_json, p.processed_at,
                       n.title AS target_title, n.publisher AS target_publisher, n.language AS target_lang,
                       n.published_at AS target_published_at, n.retrieved_at AS target_retrieved_at,
                       n.source_url AS target_url, n.investigation_id AS target_investigation_id
                FROM live_article_processing p
                JOIN live_news_items n ON n.id = p.article_id
                WHERE p.processing_status = 'completed' AND p.db_verification_json IS NOT NULL
                ORDER BY COALESCE(n.published_at, n.retrieved_at) DESC
                LIMIT ?
                """,
                (max_articles,),
            ).fetchall()

            seen_ids: Set[str] = set()
            for pr in proc_rows:
                try:
                    verif = json.loads(pr["db_verification_json"] or "{}")
                except Exception:
                    continue
                target_id = pr["article_id"]
                overall_v = verif.get("overall_verdict") or pr["db_verification_verdict"] or ""
                ev_buckets = [
                    ("supporting", verif.get("supporting_database_reports") or []),
                    ("contradicting", verif.get("contradicting_database_reports") or []),
                    ("contextual", verif.get("context_database_reports") or []),
                ]
                for bucket_cls, ev_list in ev_buckets:
                    for ev in ev_list:
                        cand_id = ev.get("article_id") or ""
                        if not cand_id or cand_id == target_id:
                            continue
                        ev_id = _stable_ev_id("EVD-NEWS", f"{target_id}|{cand_id}|{bucket_cls}")
                        if ev_id in seen_ids:
                            continue
                        seen_ids.add(ev_id)
                        cls = _normalize_classification(ev.get("stance") or bucket_cls, overall_v if bucket_cls != "contextual" else "")
                        pub = ev.get("publisher") or "Unknown"
                        p_meta = classify_parent_organization(pub, ev.get("source_url"))
                        linked_dna = sorted(set(dna_by_news_id.get(target_id, []) + dna_by_news_id.get(cand_id, [])))
                        records.append(
                            {
                                "evidence_id": ev_id,
                                "stream": "published_news",
                                "stream_label": "Published News Evidence",
                                "is_verified_news_evidence": True,
                                "classification": cls,
                                "discrepancy_classification": ev.get("discrepancy_classification") or "aligned",
                                "associated_claim": ev.get("matched_claim") or pr["target_title"],
                                "associated_article_id": target_id,
                                "associated_article_title": pr["target_title"],
                                "associated_article_publisher": pr["target_publisher"],
                                "associated_article_verdict": overall_v,
                                "associated_investigation_id": pr["target_investigation_id"],
                                "original_article_id": cand_id,
                                "original_article_title": ev.get("title") or "Stored News Article",
                                "publisher": pub,
                                "parent_organization": p_meta["parent_org"],
                                "is_aggregator": p_meta["is_aggregator"],
                                "source_url": ev.get("source_url"),
                                "language": ev.get("language") or pr["target_lang"] or "en",
                                "published_at": ev.get("published_at"),
                                "retrieved_at": ev.get("retrieved_at") or pr["processed_at"],
                                "relevant_excerpt": ev.get("relevant_excerpt") or ev.get("title") or "",
                                "matching_explanation": ev.get("rationale") or "Matched stored database article.",
                                "shared_entities": ev.get("shared_entities") or [],
                                "source_independence": {
                                    "is_independent_source": bool(ev.get("is_independent_source", False)),
                                    "dna_dependency_type": ev.get("dna_dependency_type") or "relationship_unknown",
                                    "explanation": ev.get("dna_dependency_explanation") or "",
                                    "excluded_from_independent_reason": ev.get("excluded_from_independent_count_reason"),
                                },
                                "related_dna_traces": linked_dna,
                                "related_community_leads_count": comm_matches_by_news_id.get(target_id, 0),
                                "integrity_note": (
                                    "Stored database article match; presence in the database does not automatically confirm truth. "
                                    "Inspect original publication dates, independence status, and source URLs."
                                ),
                            }
                        )

            # Also include saved public investigations' evidence_passages (`user_id IS NULL`)
            inv_ev_rows = conn.execute(
                """
                SELECT ep.id, ep.investigation_id, ep.claim_id, ep.excerpt, ep.stance,
                       ep.publication_date, ep.retrieval_date, ep.language AS ep_lang,
                       ep.is_independent, ep.relevance_score,
                       i.title AS inv_title, i.overall_verdict AS inv_verdict, i.detected_language AS inv_lang,
                       c.claim_text, es.publisher AS src_publisher, es.source_url AS src_url, es.source_category
                FROM evidence_passages ep
                JOIN investigations i ON i.id = ep.investigation_id
                LEFT JOIN claims c ON c.id = ep.claim_id
                LEFT JOIN evidence_sources es ON es.id = ep.source_id
                WHERE i.user_id IS NULL
                ORDER BY ep.retrieval_date DESC
                LIMIT 150
                """
            ).fetchall()

            for r in inv_ev_rows:
                ev_id = _stable_ev_id("EVD-INV", f"{r['investigation_id']}|{r['id']}")
                if ev_id in seen_ids:
                    continue
                seen_ids.add(ev_id)
                pub = r["src_publisher"] or "Stored Evidence Source"
                p_meta = classify_parent_organization(pub, r["src_url"])
                is_indep = bool(r["is_independent"])
                records.append(
                    {
                        "evidence_id": ev_id,
                        "stream": "published_news",
                        "stream_label": "Investigation Evidence Record",
                        "is_verified_news_evidence": True,
                        "classification": _normalize_classification(r["stance"] or "contextual", r["inv_verdict"] or ""),
                        "discrepancy_classification": "aligned" if (r["stance"] or "") == "supports" else ("genuine_contradiction" if (r["stance"] or "") == "contradicts" else "contextual"),
                        "associated_claim": r["claim_text"] or r["inv_title"],
                        "associated_article_id": None,
                        "associated_article_title": r["inv_title"],
                        "associated_article_publisher": "User Investigation",
                        "associated_article_verdict": r["inv_verdict"],
                        "associated_investigation_id": r["investigation_id"],
                        "original_article_id": r["id"],
                        "original_article_title": f"{pub} ({r['source_category'] or 'evidence'})",
                        "publisher": pub,
                        "parent_organization": p_meta["parent_org"],
                        "is_aggregator": p_meta["is_aggregator"],
                        "source_url": r["src_url"],
                        "language": r["ep_lang"] or r["inv_lang"] or "en",
                        "published_at": r["publication_date"],
                        "retrieved_at": r["retrieval_date"],
                        "relevant_excerpt": r["excerpt"] or "",
                        "matching_explanation": f"Linked during investigation {r['investigation_id']} (relevance score: {r['relevance_score']}).",
                        "shared_entities": [],
                        "source_independence": {
                            "is_independent_source": is_indep,
                            "dna_dependency_type": "independent_reporting" if is_indep else "possible_shared_source",
                            "explanation": "Evaluated in investigation evidence arbitration.",
                            "excluded_from_independent_reason": None if is_indep else "Grouped into existing source lineage.",
                        },
                        "related_dna_traces": [],
                        "related_community_leads_count": 0,
                        "integrity_note": "Extracted from a saved investigation record; verify original URL before citing.",
                    }
                )

            # 2. Stream B: Community-Submitted Leads (STRICTLY separated & privacy-safe; NEVER exposes raw unapproved text/PII!)
            comm_rows = conn.execute(
                """
                SELECT m.id AS match_id, m.report_id, m.article_id, m.matching_factors_json,
                       m.reported_before_article_published, m.temporal_summary, m.review_status, m.created_at,
                       r.category, r.language, r.approximate_location, r.submitted_at, r.status AS report_status,
                       r.is_public_summary_approved, r.public_summary_redacted,
                       n.title AS article_title, n.publisher AS article_publisher, n.source_url AS article_url,
                       n.published_at AS article_published_at, n.retrieved_at AS article_retrieved_at
                FROM community_news_matches m
                JOIN community_reports r ON r.public_report_id = m.report_id
                JOIN live_news_items n ON n.id = m.article_id
                WHERE r.is_deleted = 0
                ORDER BY m.created_at DESC
                LIMIT 100
                """
            ).fetchall()

            for cm in comm_rows:
                factors = json.loads(cm["matching_factors_json"] or "[]")
                excerpt_safe = (
                    cm["public_summary_redacted"]
                    if cm["is_public_summary_approved"]
                    else (
                        f"[Unverified anonymous community lead in {cm['approximate_location']} · Category: {cm['category']} · "
                        f"Raw description withheld pending reviewer approval]"
                    )
                )
                records.append(
                    {
                        "evidence_id": f"LEAD-{cm['match_id']}",
                        "stream": "community_leads",
                        "stream_label": "Unverified Community Lead (NOT Published News)",
                        "is_verified_news_evidence": False,
                        "classification": "contextual",
                        "discrepancy_classification": "community_lead_unverified",
                        "associated_claim": cm["article_title"],
                        "associated_article_id": cm["article_id"],
                        "associated_article_title": cm["article_title"],
                        "associated_article_publisher": cm["article_publisher"],
                        "associated_article_verdict": cm["report_status"],
                        "associated_investigation_id": None,
                        "original_article_id": cm["article_id"],
                        "original_article_title": cm["article_title"],
                        "publisher": f"Anonymous Community Lead ({cm['approximate_location']})",
                        "parent_organization": "Community Signal (Unverified)",
                        "is_aggregator": False,
                        "source_url": cm["article_url"],
                        "language": cm["language"] or "en",
                        "published_at": cm["submitted_at"],
                        "retrieved_at": cm["article_retrieved_at"] or cm["created_at"],
                        "relevant_excerpt": excerpt_safe,
                        "matching_explanation": f"{cm['temporal_summary']} Matching signals: {', '.join(factors[:4])}.",
                        "shared_entities": [],
                        "source_independence": {
                            "is_independent_source": False,
                            "dna_dependency_type": "unverified_community_lead",
                            "explanation": "Anonymous community observation — NEVER counted as confirmed published-news corroboration.",
                            "excluded_from_independent_reason": "Community reports remain unverified leads until independently corroborated by reviewers.",
                        },
                        "related_dna_traces": dna_by_news_id.get(cm["article_id"], []),
                        "related_community_leads_count": 1,
                        "community_report_id": cm["report_id"],
                        "reported_before_article_published": (
                            True if cm["reported_before_article_published"] == 1
                            else (False if cm["reported_before_article_published"] == 0 else None)
                        ),
                        "integrity_note": (
                            "UNVERIFIED COMMUNITY LEAD: Anonymous submissions do NOT prove a claim or constitute published-news evidence. "
                            "Private contact info and exact coordinates are never exposed."
                        ),
                    }
                )

            # 3. Stream C: Information DNA Provenance Metadata (explicitly NOT proof of truth!)
            for dr in dna_rows:
                try:
                    summary = json.loads(dr["summary_json"] or "{}")
                    payload = json.loads(dr["full_payload_json"] or "{}")
                except Exception:
                    continue
                origin = payload.get("origin_discovery") or {}
                indep = payload.get("independence_analysis") or {}
                langs = summary.get("languages_present") or ["en"]
                records.append(
                    {
                        "evidence_id": f"PROV-{dr['id']}",
                        "stream": "provenance",
                        "stream_label": "Information DNA Provenance (NOT Proof of Truth)",
                        "is_verified_news_evidence": False,
                        "classification": "contextual",
                        "discrepancy_classification": origin.get("origin_status") or "ORIGIN_NOT_ESTABLISHED",
                        "associated_claim": dr["title"],
                        "associated_article_id": payload.get("source_news_id"),
                        "associated_article_title": dr["title"],
                        "associated_article_publisher": origin.get("origin_publisher") or "Multiple / Unestablished",
                        "associated_article_verdict": origin.get("origin_status") or "ORIGIN_NOT_ESTABLISHED",
                        "associated_investigation_id": None,
                        "original_article_id": payload.get("source_news_id"),
                        "original_article_title": dr["title"],
                        "publisher": origin.get("origin_publisher") or "Origin Not Established",
                        "parent_organization": "Information DNA Provenance",
                        "is_aggregator": False,
                        "source_url": origin.get("origin_url"),
                        "language": langs[0] if langs else "en",
                        "published_at": origin.get("origin_timestamp"),
                        "retrieved_at": dr["created_at"],
                        "relevant_excerpt": origin.get("explanation") or "Provenance trace across stored articles.",
                        "matching_explanation": (
                            f"Traced {indep.get('articles_retrieved', 0)} article(s) across {indep.get('distinct_publishers', 0)} publisher(s); "
                            f"identifiable originals: {indep.get('identifiable_original_sources', 0)}, "
                            f"suspected syndicated copies: {indep.get('suspected_syndicated_reports', 0)}."
                        ),
                        "shared_entities": [],
                        "source_independence": {
                            "is_independent_source": False,
                            "dna_dependency_type": "provenance_metadata",
                            "explanation": origin.get("caveat") or "Provenance traces source lineage and does NOT establish factual truth.",
                            "excluded_from_independent_reason": "Provenance metadata is structural lineage context, not factual proof.",
                        },
                        "related_dna_traces": [dr["id"]],
                        "related_community_leads_count": 0,
                        "dna_trace_id": dr["id"],
                        "integrity_note": (
                            "PROVENANCE METADATA ONLY: Tracing earliest publication or syndication relationships does NOT prove "
                            "whether the underlying claim is true or false."
                        ),
                    }
                )

        # 4. Stream D: Curated Primary Reference Archive (from verified local corpus)
        for p in evidence_retrieval_service.corpus:
            pub = p.get("publisher") or "Verified Archive"
            p_meta = classify_parent_organization(pub, p.get("source_url"))
            records.append(
                {
                    "evidence_id": f"REF-{p.get('passage_id', 'ITEM')}",
                    "stream": "reference_archive",
                    "stream_label": "Primary Reference Archive",
                    "is_verified_news_evidence": True,
                    "classification": "contextual",
                    "discrepancy_classification": "reference_record",
                    "associated_claim": p.get("claim_topic") or p.get("title") or pub,
                    "associated_article_id": None,
                    "associated_article_title": p.get("title") or p.get("passage_id"),
                    "associated_article_publisher": pub,
                    "associated_article_verdict": p.get("source_category") or "reference",
                    "associated_investigation_id": None,
                    "original_article_id": p.get("passage_id"),
                    "original_article_title": p.get("title") or p.get("passage_id"),
                    "publisher": pub,
                    "parent_organization": p_meta["parent_org"],
                    "is_aggregator": False,
                    "source_url": p.get("source_url"),
                    "language": p.get("language") or "en",
                    "published_at": p.get("publication_date"),
                    "retrieved_at": p.get("retrieval_date"),
                    "relevant_excerpt": p.get("excerpt") or "",
                    "matching_explanation": f"Curated primary/official reference passage ({p.get('source_category', 'archive')}).",
                    "shared_entities": [],
                    "source_independence": {
                        "is_independent_source": True,
                        "dna_dependency_type": "primary_reference",
                        "explanation": "Curated primary reference record preserved for interactive claim verification.",
                        "excluded_from_independent_reason": None,
                    },
                    "related_dna_traces": [],
                    "related_community_leads_count": 0,
                    "integrity_note": "Curated local reference record; verify original URL for updates.",
                }
            )

        return {"records": records}

    def query_evidence(
        self,
        q: Optional[str] = None,
        stream: str = "all",
        classification: str = "all",
        language: str = "all",
        publisher: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        investigation_id: Optional[str] = None,
        article_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 24,
    ) -> Dict[str, Any]:
        all_recs = self._collect_all_records()["records"]

        stream_counts = Counter(r["stream"] for r in all_recs)
        class_counts = Counter(r["classification"] for r in all_recs)
        publishers = sorted({r["publisher"] for r in all_recs if r.get("publisher")})

        filtered: List[Dict[str, Any]] = []
        q_low = (q or "").strip().lower()
        pub_low = (publisher or "").strip().lower()

        for r in all_recs:
            if stream and stream != "all" and r["stream"] != stream:
                continue
            if classification and classification != "all" and r["classification"] != classification:
                continue
            if language and language != "all" and (r.get("language") or "en").lower() != language.lower():
                continue
            if pub_low and pub_low not in (r.get("publisher") or "").lower() and pub_low not in (r.get("parent_organization") or "").lower():
                continue
            if investigation_id and r.get("associated_investigation_id") != investigation_id:
                continue
            if article_id and article_id not in (r.get("associated_article_id"), r.get("original_article_id")):
                continue
            if date_from:
                ts = (r.get("published_at") or r.get("retrieved_at") or "")[:10]
                if ts and ts < date_from[:10]:
                    continue
            if date_to:
                ts = (r.get("published_at") or r.get("retrieved_at") or "")[:10]
                if ts and ts > date_to[:10]:
                    continue
            if q_low:
                hay = " ".join(
                    [
                        r.get("evidence_id") or "",
                        r.get("associated_claim") or "",
                        r.get("original_article_title") or "",
                        r.get("publisher") or "",
                        r.get("relevant_excerpt") or "",
                        r.get("matching_explanation") or "",
                    ]
                ).lower()
                if q_low not in hay:
                    continue
            filtered.append(r)

        page = max(1, page)
        page_size = max(1, min(100, page_size))
        total = len(filtered)
        start = (page - 1) * page_size
        page_items = filtered[start : start + page_size]

        return {
            "items": page_items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "stream_counts": dict(stream_counts),
            "classification_counts": dict(class_counts),
            "available_publishers": publishers[:60],
            "integrity_rules": [
                "Published news evidence, anonymous community leads, and Information DNA provenance metadata are strictly separated.",
                "Presence of an article in the TruthLens database does NOT verify a claim.",
                "Syndicated or duplicate articles are never counted as independent corroboration.",
                "Community-submitted leads remain unverified observations and never constitute published-news proof.",
            ],
        }

    def get_evidence_detail(self, evidence_id: str) -> Optional[Dict[str, Any]]:
        for r in self._collect_all_records()["records"]:
            if r["evidence_id"] == evidence_id:
                return r
        return None

    def get_article_unified_context(self, article_id: str) -> Optional[Dict[str, Any]]:
        """Connect Live News + Evidence Explorer + Information DNA + Community Leads cleanly for one article."""
        with self.db.connection() as conn:
            art = conn.execute("SELECT * FROM live_news_items WHERE id = ?", (article_id,)).fetchone()
            if not art:
                return None
            proc = conn.execute("SELECT * FROM live_article_processing WHERE article_id = ?", (article_id,)).fetchone()
            dna_rows = conn.execute(
                """
                SELECT DISTINCT ni.id, ni.title, ni.status, ni.created_at
                FROM narrative_articles na
                JOIN narrative_investigations ni ON ni.id = na.investigation_id
                WHERE na.live_news_id = ? AND ni.mode = 'information_dna' AND ni.user_id IS NULL
                ORDER BY ni.created_at DESC LIMIT 5
                """,
                (article_id,),
            ).fetchall()
            comm_matches = conn.execute(
                """
                SELECT m.id, m.report_id, m.reported_before_article_published, m.temporal_summary,
                       r.category, r.approximate_location, r.submitted_at, r.status
                FROM community_news_matches m
                JOIN community_reports r ON r.public_report_id = m.report_id
                WHERE m.article_id = ? AND r.is_deleted = 0
                ORDER BY m.created_at DESC LIMIT 10
                """,
                (article_id,),
            ).fetchall()

        db_verif = json.loads(proc["db_verification_json"]) if (proc and proc["db_verification_json"]) else None
        ev_recs = self.query_evidence(article_id=article_id, page=1, page_size=30)["items"]

        return {
            "article": dict(art),
            "processing_status": proc["processing_status"] if proc else "pending",
            "published_news_verification": db_verif,
            "evidence_records": [e for e in ev_recs if e["stream"] == "published_news"],
            "information_dna_traces": [dict(d) for d in dna_rows],
            "community_leads_separated": {
                "count": len(comm_matches),
                "is_verified_news_evidence": False,
                "disclaimer": "Anonymous community leads are strictly separated from published news evidence and require independent reviewer verification.",
                "items": [dict(c) for c in comm_matches],
            },
        }


evidence_explorer_service = EvidenceExplorerService()
