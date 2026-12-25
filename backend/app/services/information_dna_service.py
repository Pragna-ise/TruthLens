"""
TruthLens 2.5 Information DNA — Story Origin Tracing & Provenance Intelligence (Part 5)
---------------------------------------------------------------------------------------
Standalone provenance engine decoupled completely from retired Narrative Evolution.
Works directly with the Live News database (`live_news_items`), URLs, pasted articles,
and claim verification records.

NON-NEGOTIABLE INTEGRITY RULES:
  1. Never infers publication order from search result order.
  2. Never invents missing publication timestamps.
  3. Explicitly distinguishes `confirmed_original_source`, `earliest_discovered_report`,
     and `ORIGIN_NOT_ESTABLISHED`.
  4. Classifies every source relationship into the exact 8 transparent classes:
       directly_cited_source, explicit_news_agency_attribution, shared_primary_document,
       likely_syndication, strong_textual_similarity, possible_shared_source,
       independent_reporting, relationship_unknown.
  5. Never assumes Kannada articles were translated from English solely from similarity.
  6. Never equates publisher count with evidence independence; zero unvalidated numeric scores.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from fastapi import HTTPException

from ..core.security import safe_http_get, validate_external_url
from ..db.database import TruthLensDatabase, db
from .article_provenance_utils import (
    article_canonical_entities,
    canonical_url,
    extract_structured_claims,
    ingest_article_inputs,
    jaccard,
    list_dna_traces,
    load_dna_trace,
    parse_iso_dt,
    persist_dna_trace,
    shingles,
    substantive_tokens,
)
from .claim_service import claim_service
from .cross_lingual_service import cross_lingual_service
from .multilingual_service import multilingual_service

BROAD_VAGUE_TOPICS = {
    "politics", "sports", "technology", "news", "india", "karnataka", "bengaluru",
    "economy", "business", "health", "crime", "cricket", "elections", "weather",
    "government", "world", "breaking news", "latest news", "current events",
    "ರಾಜಕೀಯ", "ಕ್ರೀಡೆ", "ತಂತ್ರಜ್ಞಾನ", "ಸುದ್ದಿ", "ಭಾರತ", "ಕರ್ನಾಟಕ",
}

DEPENDENCY_CLASSES = (
    "directly_cited_source",
    "explicit_news_agency_attribution",
    "shared_primary_document",
    "likely_syndication",
    "strong_textual_similarity",
    "possible_shared_source",
    "independent_reporting",
    "relationship_unknown",
)


class InformationDnaService:
    """Story Origin Tracing, Dependency Classification, Cross-Lingual Propagation & Evidence Independence."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db

    # ------------------------------------------------------------------
    # 1. Story Origin Discovery Engine
    # ------------------------------------------------------------------
    def _discover_origin(
        self,
        articles: List[Dict[str, Any]],
        dependencies: List[Dict[str, Any]],
        primary_sources: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        if not articles:
            return {
                "origin_status": "ORIGIN_NOT_ESTABLISHED",
                "origin_article_id": None,
                "origin_publisher": None,
                "origin_url": None,
                "origin_timestamp": None,
                "timestamp_provenance": "none",
                "primary_document_anchor": None,
                "explanation": "No articles or source documents were available to trace story origin.",
                "caveat": "Supply at least two articles, URLs, or Live News items to trace provenance.",
            }

        dated: List[Tuple[datetime, Dict[str, Any]]] = []
        undated: List[Dict[str, Any]] = []
        for a in articles:
            dt = parse_iso_dt(a.get("published_at"))
            if dt:
                dated.append((dt, a))
            else:
                undated.append(a)
        dated.sort(key=lambda x: x[0])

        inbound_direct: Dict[str, int] = {}
        for dep in dependencies:
            if dep["relationship_type"] == "directly_cited_source":
                inbound_direct[dep["source_node_id"]] = inbound_direct.get(dep["source_node_id"], 0) + 1

        if not dated:
            if primary_sources and any(ps["citing_article_count"] >= 2 for ps in primary_sources):
                top_ps = sorted(primary_sources, key=lambda x: x["citing_article_count"], reverse=True)[0]
                return {
                    "origin_status": "ORIGIN_NOT_ESTABLISHED",
                    "origin_article_id": None,
                    "origin_publisher": None,
                    "origin_url": top_ps.get("url"),
                    "origin_timestamp": None,
                    "timestamp_provenance": "retrieval_only",
                    "primary_document_anchor": top_ps["document_label"],
                    "explanation": (
                        f"Multiple articles reference '{top_ps['document_label']}', but publication timestamps are missing "
                        "across submitted articles; exact publication sequence and confirmed original source cannot be established."
                    ),
                    "caveat": "TruthLens never infers publication order from search result order or invents missing timestamps.",
                }
            return {
                "origin_status": "ORIGIN_NOT_ESTABLISHED",
                "origin_article_id": None,
                "origin_publisher": None,
                "origin_url": None,
                "origin_timestamp": None,
                "timestamp_provenance": "retrieval_only",
                "primary_document_anchor": None,
                "explanation": (
                    "Original publication timestamps are unavailable for all submitted articles. "
                    "Publication order and story origin cannot be established."
                ),
                "caveat": "TruthLens never infers chronological origin from search result ordering or retrieval timestamps.",
            }

        earliest_dt, earliest_art = dated[0]
        tied_earliest = [a for dt, a in dated if abs((dt - earliest_dt).total_seconds()) <= 60]
        if len(tied_earliest) > 1 and not inbound_direct.get(earliest_art["id"]):
            return {
                "origin_status": "ORIGIN_NOT_ESTABLISHED",
                "origin_article_id": None,
                "origin_publisher": None,
                "origin_url": None,
                "origin_timestamp": earliest_art.get("published_at"),
                "timestamp_provenance": "conflicting_or_tied_timestamps",
                "primary_document_anchor": primary_sources[0]["document_label"] if primary_sources else None,
                "explanation": (
                    f"Multiple publishers ({', '.join(a['publisher'] for a in tied_earliest[:3])}) share an identical/indistinguishable "
                    "earliest timestamp with no explicit citation establishing which published first."
                ),
                "caveat": "Tied timestamps without direct citation cannot establish original authorship.",
            }

        is_primary_type = earliest_art["source_type"] in ("official_document", "press_release", "wire_report")
        is_directly_cited = inbound_direct.get(earliest_art["id"], 0) >= 1
        if (is_primary_type or is_directly_cited) and len(undated) == 0:
            basis = (
                "official primary document/press release with earliest verified timestamp"
                if is_primary_type
                else f"earliest verified publication timestamp and explicitly cited by {inbound_direct[earliest_art['id']]} downstream report(s)"
            )
            return {
                "origin_status": "confirmed_original_source",
                "origin_article_id": earliest_art["id"],
                "origin_publisher": earliest_art["publisher"],
                "origin_url": earliest_art.get("source_url"),
                "origin_timestamp": earliest_art.get("published_at"),
                "timestamp_provenance": earliest_art["timestamp_provenance"],
                "primary_document_anchor": primary_sources[0]["document_label"] if primary_sources else earliest_art["title"],
                "explanation": f"{earliest_art['publisher']} is identified as the confirmed original source within this evidence set ({basis}).",
                "caveat": "Confirmed relative to the inspected evidence set and verified citations; external archives outside retrieved sources could hold prior drafts.",
            }

        undated_note = f" ({len(undated)} additional article(s) lacked publication timestamps and could not be ordered chronologically.)" if undated else ""
        return {
            "origin_status": "earliest_discovered_report",
            "origin_article_id": earliest_art["id"],
            "origin_publisher": earliest_art["publisher"],
            "origin_url": earliest_art.get("source_url"),
            "origin_timestamp": earliest_art.get("published_at"),
            "timestamp_provenance": earliest_art["timestamp_provenance"],
            "primary_document_anchor": primary_sources[0]["document_label"] if primary_sources else None,
            "explanation": (
                f"{earliest_art['publisher']} ({earliest_art.get('published_at')}) is the earliest discovered report "
                f"among retrieved sources, NOT necessarily the confirmed original source.{undated_note}"
            ),
            "caveat": "Earliest discovered publication timestamp reflects only retrieved articles; earlier unretrieved reporting or primary releases may exist.",
        }

    # ------------------------------------------------------------------
    # 2. Reusable Pair Dependency & Eight-Class Information Dependency Detection
    # ------------------------------------------------------------------
    def classify_pair_dependency(
        self,
        a1: Dict[str, Any],
        a2: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """Classify provenance relationship between two normalized articles (reused by DB-only verification)."""
        dt1, dt2 = parse_iso_dt(a1.get("published_at")), parse_iso_dt(a2.get("published_at"))
        direction_basis = "undirected_missing_timestamp"
        if dt1 and dt2:
            if dt2 < dt1:
                a1, a2 = a2, a1
                dt1, dt2 = dt2, dt1
            direction_basis = "verified_timestamp_order"

        def _cites(child: Dict[str, Any], parent: Dict[str, Any]) -> bool:
            if parent.get("canonical_url") and any(
                canonical_url(u) == parent["canonical_url"] for u in child["citations"]["inline_urls"]
            ):
                return True
            p_low = parent["publisher"].lower()
            return any(p_low in s.lower() or s.lower() in p_low for s in child["citations"]["attributed_sources"])

        cites_1_to_2 = _cites(a1, a2)
        cites_2_to_1 = _cites(a2, a1)
        if cites_1_to_2 and not cites_2_to_1:
            a1, a2 = a2, a1
            cites_2_to_1 = True
            direction_basis = "explicit_citation"
        elif cites_2_to_1:
            direction_basis = "explicit_citation"

        s_jacc = jaccard(shingles(f"{a1['title']} {a1['raw_text']}", 4), shingles(f"{a2['title']} {a2['raw_text']}", 4))
        t_jacc = jaccard(substantive_tokens(f"{a1['title']} {a1['raw_text']}"), substantive_tokens(f"{a2['title']} {a2['raw_text']}"))
        shared_ents = sorted(article_canonical_entities(a1) & article_canonical_entities(a2))

        docs1 = {d.lower(): d for d in a1["citations"]["official_documents"]}
        docs2 = {d.lower(): d for d in a2["citations"]["official_documents"]}
        shared_docs = [docs1[k] for k in sorted(set(docs1) & set(docs2))]
        quotes1 = {q.lower(): q for q in a1["quotes"]}
        quotes2 = {q.lower(): q for q in a2["quotes"]}
        shared_quotes = [quotes1[k] for k in sorted(set(quotes1) & set(quotes2))]
        same_agency = bool(a1.get("agency_attribution") and a1.get("agency_attribution") == a2.get("agency_attribution"))
        is_cross_lingual = a1["language"] != a2["language"] and (
            "kn" in (a1["language"], a2["language"]) or "mixed" in (a1["language"], a2["language"])
        )
        same_event = len(shared_ents) >= 1 or t_jacc >= 0.14

        unresolved_item: Optional[Dict[str, Any]] = None
        if not same_event and not cites_2_to_1 and not same_agency and not shared_docs:
            rel_type = "relationship_unknown"
            expl = f"No verifiable dependency or shared event provenance found between {a1['publisher']} and {a2['publisher']}."
            unresolved_item = {
                "article_a_id": a1["id"],
                "article_b_id": a2["id"],
                "publishers": [a1["publisher"], a2["publisher"]],
                "reason": "Articles appear to cover distinct events or lack verifiable provenance links.",
            }
        elif cites_2_to_1:
            rel_type = "directly_cited_source"
            expl = f"{a2['publisher']} directly cites or links to {a1['publisher']}."
        elif same_agency:
            rel_type = "explicit_news_agency_attribution"
            expl = (
                f"Both {a1['publisher']} and {a2['publisher']} carry explicit {a1['agency_attribution']} agency attribution; "
                "syndicated agency reporting rather than independent reporting."
            )
        elif shared_docs:
            rel_type = "shared_primary_document"
            expl = f"Both {a1['publisher']} and {a2['publisher']} rely on the same primary document ({shared_docs[0]})."
        elif s_jacc >= 0.35 or (t_jacc >= 0.62 and not is_cross_lingual):
            rel_type = "likely_syndication"
            expl = (
                f"High verbatim 4-gram shingle overlap ({s_jacc:.2f}) between {a1['publisher']} and {a2['publisher']} "
                "indicates likely syndication or shared wire text."
            )
        elif s_jacc >= 0.16 or (shared_quotes and not is_cross_lingual):
            rel_type = "strong_textual_similarity"
            expl = (
                f"Shared verbatim quotes or phrasing overlap (shingle Jaccard {s_jacc:.2f}) detected between "
                f"{a1['publisher']} and {a2['publisher']}; exact copying direction unconfirmed without direct citation."
            )
        elif is_cross_lingual:
            cl = cross_lingual_service.compare(
                a1["raw_text"][:500],
                a2["raw_text"][:500],
                label_a=a1["publisher"],
                label_b=a2["publisher"],
            )
            if cl["same_topic_aligned"]:
                rel_type = "possible_shared_source"
                expl = (
                    f"Cross-lingual alignment between {a1['publisher']} ({a1['language'].upper()}) and "
                    f"{a2['publisher']} ({a2['language'].upper()}) on shared entities ({shared_ents[:4]}); "
                    "labeled possible_cross_lingual_similarity — translation direction is NOT assumed without explicit citation."
                )
            else:
                rel_type = "relationship_unknown"
                expl = f"Cross-lingual provenance between {a1['publisher']} and {a2['publisher']} could not be confirmed."
                unresolved_item = {
                    "article_a_id": a1["id"],
                    "article_b_id": a2["id"],
                    "publishers": [a1["publisher"], a2["publisher"]],
                    "reason": "Insufficient cross-lingual alignment or missing citations to establish provenance.",
                }
        elif (
            a1["publisher"].lower() != a2["publisher"].lower()
            and s_jacc < 0.08
            and not shared_quotes
            and (
                len(a1["citations"]["attributed_sources"]) > 0
                or len(a2["citations"]["attributed_sources"]) > 0
                or len(a1["quotes"]) > 0
                or len(a2["quotes"]) > 0
            )
        ):
            rel_type = "independent_reporting"
            expl = (
                f"{a1['publisher']} and {a2['publisher']} cover the same event with distinct wording (shingle overlap {s_jacc:.2f}), "
                "no shared wire attribution, and distinct cited sources/quotes — consistent with independent reporting."
            )
        elif len(shared_ents) >= 2 and s_jacc < 0.16 and not (dt1 and dt2):
            rel_type = "relationship_unknown"
            expl = (
                f"{a1['publisher']} and {a2['publisher']} discuss the same entities ({shared_ents[:3]}), "
                "but missing publication timestamps and absence of explicit citations prevent establishing dependency."
            )
            unresolved_item = {
                "article_a_id": a1["id"],
                "article_b_id": a2["id"],
                "publishers": [a1["publisher"], a2["publisher"]],
                "reason": "Missing publication timestamps and no explicit citation or wire attribution.",
            }
        elif len(shared_ents) >= 1 and t_jacc >= 0.18:
            rel_type = "possible_shared_source"
            expl = (
                f"{a1['publisher']} and {a2['publisher']} report overlapping facts/entities ({shared_ents[:4]}) "
                "without explicit citation or wire copy; may stem from a shared briefing or independent coverage."
            )
        else:
            rel_type = "relationship_unknown"
            expl = f"Insufficient provenance evidence to classify dependency between {a1['publisher']} and {a2['publisher']}."
            unresolved_item = {
                "article_a_id": a1["id"],
                "article_b_id": a2["id"],
                "publishers": [a1["publisher"], a2["publisher"]],
                "reason": "No direct citation, agency tag, primary doc, or strong textual lineage detected.",
            }

        dep_rec = {
            "id": f"DNAREL-{uuid.uuid4().hex[:8].upper()}",
            "relation_domain": "source_dependency",
            "source_node_id": a1["id"],
            "target_node_id": a2["id"],
            "source_publisher": a1["publisher"],
            "target_publisher": a2["publisher"],
            "source_language": a1["language"],
            "target_language": a2["language"],
            "relationship_type": rel_type,
            "direction_basis": direction_basis,
            "explanation": expl,
            "evidence": {
                "shingle_overlap": round(s_jacc, 4),
                "token_overlap": round(t_jacc, 4),
                "shared_entities": shared_ents[:6],
                "shared_agency": a1.get("agency_attribution") if same_agency else None,
                "shared_documents": shared_docs,
                "shared_quotes": shared_quotes[:3],
                "direct_citation_detected": cites_2_to_1,
            },
        }

        cl_item: Optional[Dict[str, Any]] = None
        if is_cross_lingual:
            if cites_2_to_1:
                cl_prop_status = "confirmed_cross_lingual_citation"
                cl_prop_note = f"{a2['publisher']} ({a2['language'].upper()}) explicitly cites {a1['publisher']} ({a1['language'].upper()})."
            elif rel_type in ("possible_shared_source", "shared_primary_document", "explicit_news_agency_attribution"):
                cl_prop_status = "possible_cross_lingual_similarity"
                cl_prop_note = (
                    f"Equivalent event coverage observed in {a1['language'].upper()} ({a1['publisher']}) and "
                    f"{a2['language'].upper()} ({a2['publisher']}). Translation direction is NOT assumed without explicit citation."
                )
            else:
                cl_prop_status = "cross_lingual_origin_unknown"
                cl_prop_note = "Cross-lingual propagation order cannot be verified from available metadata."
            cl_item = {
                "article_a_id": a1["id"],
                "article_b_id": a2["id"],
                "publisher_a": a1["publisher"],
                "publisher_b": a2["publisher"],
                "language_a": a1["language"],
                "language_b": a2["language"],
                "original_title_a": a1["title"],
                "original_title_b": a2["title"],
                "propagation_status": cl_prop_status,
                "direction_basis": direction_basis,
                "published_at_a": a1.get("published_at"),
                "published_at_b": a2.get("published_at"),
                "explanation": cl_prop_note,
            }

        return dep_rec, cl_item, unresolved_item

    def _classify_dependencies(
        self,
        articles: List[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
        dependencies: List[Dict[str, Any]] = []
        cross_lingual_links: List[Dict[str, Any]] = []
        unresolved: List[Dict[str, Any]] = []

        for i in range(len(articles)):
            for j in range(i + 1, len(articles)):
                dep_rec, cl_item, unres = self.classify_pair_dependency(articles[i], articles[j])
                dependencies.append(dep_rec)
                if cl_item:
                    cross_lingual_links.append(cl_item)
                if unres:
                    unresolved.append(unres)
        return dependencies, cross_lingual_links, unresolved

    # ------------------------------------------------------------------
    # 3. Primary Source Tracing
    # ------------------------------------------------------------------
    def _trace_primary_sources(self, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        doc_map: Dict[str, Dict[str, Any]] = {}
        for a in articles:
            if a["source_type"] in ("official_document", "press_release", "fact_check"):
                key = (a.get("canonical_url") or a["title"]).lower()
                doc_map.setdefault(
                    key,
                    {
                        "id": "PRIM-" + hashlib.sha256(key.encode()).hexdigest()[:8].upper(),
                        "document_label": f"{a['publisher']}: {a['title'][:80]}",
                        "source_type": a["source_type"],
                        "url": a.get("source_url"),
                        "published_at": a.get("published_at"),
                        "citing_article_ids": [],
                        "citing_publishers": [],
                        "verified_present_in_investigation": True,
                    },
                )
                doc_map[key]["citing_article_ids"].append(a["id"])
                if a["publisher"] not in doc_map[key]["citing_publishers"]:
                    doc_map[key]["citing_publishers"].append(a["publisher"])

            for dref in a["citations"]["official_documents"]:
                key = dref.lower()
                doc_map.setdefault(
                    key,
                    {
                        "id": "PRIM-" + hashlib.sha256(key.encode()).hexdigest()[:8].upper(),
                        "document_label": dref,
                        "source_type": "referenced_official_document",
                        "url": a["citations"]["inline_urls"][0] if a["citations"]["inline_urls"] else None,
                        "published_at": None,
                        "citing_article_ids": [],
                        "citing_publishers": [],
                        "verified_present_in_investigation": False,
                    },
                )
                if a["id"] not in doc_map[key]["citing_article_ids"]:
                    doc_map[key]["citing_article_ids"].append(a["id"])
                if a["publisher"] not in doc_map[key]["citing_publishers"]:
                    doc_map[key]["citing_publishers"].append(a["publisher"])

        out: List[Dict[str, Any]] = []
        for rec in doc_map.values():
            rec["citing_article_count"] = len(rec["citing_article_ids"])
            out.append(rec)
        out.sort(key=lambda x: x["citing_article_count"], reverse=True)
        return out

    # ------------------------------------------------------------------
    # 4. Interactive Information DNA Provenance Graph
    # ------------------------------------------------------------------
    def _build_dna_graph(
        self,
        articles: List[Dict[str, Any]],
        dependencies: List[Dict[str, Any]],
        primary_sources: List[Dict[str, Any]],
        origin: Dict[str, Any],
    ) -> Dict[str, Any]:
        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, Any]] = []
        seen_agencies: Set[str] = set()

        for ps in primary_sources:
            nodes.append(
                {
                    "id": ps["id"],
                    "node_type": "primary_document",
                    "label": ps["document_label"][:70],
                    "url": ps.get("url"),
                    "published_at": ps.get("published_at"),
                    "provenance_status": "verified_primary_document" if ps["verified_present_in_investigation"] else "referenced_primary_document",
                    "citing_publishers": ps["citing_publishers"],
                }
            )
            for aid in ps["citing_article_ids"]:
                edges.append(
                    {
                        "source": ps["id"],
                        "target": aid,
                        "relationship_type": "shared_primary_document",
                        "label": "cited primary source",
                        "explanation": f"Referenced primary document '{ps['document_label']}'.",
                    }
                )

        for a in articles:
            if a.get("agency_attribution"):
                ag = a["agency_attribution"]
                ag_id = f"AGENCY-{ag.upper()}"
                if ag_id not in seen_agencies:
                    seen_agencies.add(ag_id)
                    nodes.append(
                        {
                            "id": ag_id,
                            "node_type": "wire_agency",
                            "label": f"{ag} News Agency",
                            "provenance_status": "wire_syndication_hub",
                        }
                    )
                edges.append(
                    {
                        "source": ag_id,
                        "target": a["id"],
                        "relationship_type": "explicit_news_agency_attribution",
                        "label": f"{ag} attribution",
                        "explanation": f"{a['publisher']} carries explicit {ag} attribution.",
                    }
                )

            prov_status = (
                origin["origin_status"]
                if origin.get("origin_article_id") == a["id"]
                else ("duplicate_copy" if a["is_duplicate"] else ("timestamp_missing" if not a.get("published_at") else "propagated_or_independent_report"))
            )
            nodes.append(
                {
                    "id": a["id"],
                    "node_type": "article",
                    "label": a["publisher"],
                    "title": a["title"],
                    "publisher": a["publisher"],
                    "url": a.get("source_url"),
                    "published_at": a.get("published_at"),
                    "updated_at": a.get("updated_at"),
                    "retrieved_at": a["retrieved_at"],
                    "timestamp_provenance": a["timestamp_provenance"],
                    "language": a["language"],
                    "source_type": a["source_type"],
                    "agency_attribution": a.get("agency_attribution"),
                    "provenance_status": prov_status,
                    "is_origin_candidate": origin.get("origin_article_id") == a["id"],
                    "quotes": a["quotes"][:3],
                    "citations": a["citations"],
                }
            )

        for d in dependencies:
            if d["relationship_type"] != "relationship_unknown":
                edges.append(
                    {
                        "source": d["source_node_id"],
                        "target": d["target_node_id"],
                        "relationship_type": d["relationship_type"],
                        "label": d["relationship_type"].replace("_", " "),
                        "direction_basis": d["direction_basis"],
                        "explanation": d["explanation"],
                    }
                )
        return {"nodes": nodes, "edges": edges}

    # ------------------------------------------------------------------
    # 5. Evidence Independence Analyzer (EXACT counts, ZERO unvalidated scores)
    # ------------------------------------------------------------------
    def _analyze_independence(
        self,
        articles: List[Dict[str, Any]],
        dependencies: List[Dict[str, Any]],
        primary_sources: List[Dict[str, Any]],
        unresolved: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        syndicated_or_dep_ids: Set[str] = set()
        for d in dependencies:
            if d["relationship_type"] in (
                "directly_cited_source",
                "explicit_news_agency_attribution",
                "shared_primary_document",
                "likely_syndication",
            ):
                syndicated_or_dep_ids.add(d["target_node_id"])
        for a in articles:
            if a["is_duplicate"]:
                syndicated_or_dep_ids.add(a["id"])

        distinct_pubs = len({a["publisher"].lower() for a in articles})
        identifiable_originals = sum(
            1 for a in articles if (not a["is_duplicate"]) and (a["id"] not in syndicated_or_dep_ids)
        )
        independent_pairs = sum(1 for d in dependencies if d["relationship_type"] == "independent_reporting")
        syndicated_count = len(syndicated_or_dep_ids)

        amplification_warning = None
        if distinct_pubs >= 2 and syndicated_count > 0 and identifiable_originals <= 1:
            amplification_warning = (
                f"Syndication amplification detected: {distinct_pubs} distinct publishers trace back to "
                f"{max(1, identifiable_originals)} identifiable source lineage(s). Multiple publishers repeating "
                "the same wire/release do NOT constitute independent corroboration."
            )

        return {
            "articles_retrieved": len(articles),
            "distinct_publishers": distinct_pubs,
            "identifiable_original_sources": identifiable_originals,
            "independent_primary_references": len(primary_sources),
            "suspected_syndicated_reports": syndicated_count,
            "independent_reporting_pairs": independent_pairs,
            "unresolved_relationships": len(unresolved),
            "amplification_warning": amplification_warning,
            "scoring_policy": "TruthLens reports exact traceable source counts rather than unvalidated numeric independence scores.",
        }

    # ------------------------------------------------------------------
    # 6. Propagation Timeline
    # ------------------------------------------------------------------
    def _build_propagation_timeline(
        self,
        articles: List[Dict[str, Any]],
        origin: Dict[str, Any],
        dependencies: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        dated = sorted(
            [(dt, a) for a in articles if (dt := parse_iso_dt(a.get("published_at"))) is not None],
            key=lambda x: x[0],
        )
        undated = [a for a in articles if parse_iso_dt(a.get("published_at")) is None]
        dep_by_target: Dict[str, List[Dict[str, Any]]] = {}
        for d in dependencies:
            dep_by_target.setdefault(d["target_node_id"], []).append(d)

        timeline: List[Dict[str, Any]] = []
        for _, a in dated:
            if origin.get("origin_article_id") == a["id"]:
                ev_type = (
                    "confirmed_original_source"
                    if origin["origin_status"] == "confirmed_original_source"
                    else "earliest_discovered_report"
                )
            elif a["source_type"] in ("official_document", "press_release"):
                ev_type = "primary_document_release"
            elif any(d["relationship_type"] in ("explicit_news_agency_attribution", "likely_syndication") for d in dep_by_target.get(a["id"], [])):
                ev_type = "syndicated_or_agency_propagation"
            elif any(d["relationship_type"] == "directly_cited_source" for d in dep_by_target.get(a["id"], [])):
                ev_type = "downstream_cited_report"
            else:
                ev_type = "subsequent_report"

            timeline.append(
                {
                    "id": f"DNATL-{len(timeline) + 1:03d}-{uuid.uuid4().hex[:5].upper()}",
                    "event_type": ev_type,
                    "timestamp_value": a["published_at"],
                    "timestamp_type": "original_published",
                    "source_article_id": a["id"],
                    "source_url": a.get("source_url"),
                    "publisher": a["publisher"],
                    "language": a["language"],
                    "summary": f"[{ev_type.replace('_', ' ')}] {a['publisher']}: {a['title']}",
                    "details": {
                        "agency_attribution": a.get("agency_attribution"),
                        "source_type": a["source_type"],
                        "retrieved_at": a["retrieved_at"],
                    },
                }
            )
            if a.get("has_correction_or_update"):
                timeline.append(
                    {
                        "id": f"DNATL-{len(timeline) + 1:03d}-{uuid.uuid4().hex[:5].upper()}",
                        "event_type": "correction_or_update",
                        "timestamp_value": a.get("updated_at") or a.get("published_at"),
                        "timestamp_type": "last_updated" if a.get("updated_at") else "original_published",
                        "source_article_id": a["id"],
                        "source_url": a.get("source_url"),
                        "publisher": a["publisher"],
                        "language": a["language"],
                        "summary": f"Correction/update documented in {a['publisher']}: {a['title']}",
                        "details": {"updated_at": a.get("updated_at")},
                    }
                )

        for a in undated:
            timeline.append(
                {
                    "id": f"DNATL-{len(timeline) + 1:03d}-{uuid.uuid4().hex[:5].upper()}",
                    "event_type": "timestamp_unavailable_unordered",
                    "timestamp_value": a["retrieved_at"],
                    "timestamp_type": "retrieval_time",
                    "source_article_id": a["id"],
                    "source_url": a.get("source_url"),
                    "publisher": a["publisher"],
                    "language": a["language"],
                    "summary": f"{a['publisher']} (original publication timestamp unknown — not ordered chronologically): {a['title']}",
                    "details": {"timestamp_provenance": "retrieval_only"},
                }
            )
        return timeline

    # ------------------------------------------------------------------
    # 7. Create Trace, Direct Live News DB Bridge, Read, Add, Export
    # ------------------------------------------------------------------
    def create_dna_investigation(
        self,
        title: str,
        claim_or_story: str = "",
        urls: Optional[List[str]] = None,
        live_news_ids: Optional[List[str]] = None,
        articles: Optional[List[Dict[str, Any]]] = None,
        user_id: Optional[str] = None,
        source_news_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        inv_id = f"DNA-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
        now_iso = datetime.now(timezone.utc).isoformat()

        ingested, warnings = ingest_article_inputs(self.db, urls=urls, live_news_ids=live_news_ids, articles=articles)
        claims = extract_structured_claims(ingested)
        primary_sources = self._trace_primary_sources(ingested)
        dependencies, cross_lingual_prop, unresolved = self._classify_dependencies(ingested)
        origin = self._discover_origin(ingested, dependencies, primary_sources)
        independence = self._analyze_independence(ingested, dependencies, primary_sources, unresolved)
        timeline = self._build_propagation_timeline(ingested, origin, dependencies)
        graph = self._build_dna_graph(ingested, dependencies, primary_sources, origin)

        payload: Dict[str, Any] = {
            "id": inv_id,
            "mode": "information_dna",
            "source_news_id": source_news_id,
            "user_id": user_id,
            "title": title.strip() or (claim_or_story.strip()[:90] if claim_or_story else "Information DNA Provenance Trace"),
            "event_description": claim_or_story.strip(),
            "status": "insufficient_articles" if len(ingested) < 2 else "completed",
            "created_at": now_iso,
            "updated_at": now_iso,
            "summary": {
                "origin_status": origin["origin_status"],
                **independence,
                "languages_present": sorted({a["language"] for a in ingested}),
            },
            "ingestion_warnings": warnings,
            "origin_discovery": origin,
            "independence_analysis": independence,
            "articles": ingested,
            "claims": claims,
            "source_dependencies": dependencies,
            "cross_lingual_propagation": cross_lingual_prop,
            "primary_sources": primary_sources,
            "unresolved_relationships": unresolved,
            "timeline": timeline,
            "provenance_graph": graph,
            "limitations": [
                "Information DNA traces provenance only across retrieved or stored database articles; earlier unretrieved reporting or private wire feeds may exist.",
                "Publication order is never inferred from search result order or retrieval timestamps.",
                "Cross-lingual similarity between English and Kannada is never assumed to prove translation direction without explicit citation.",
                "Evidence independence is reported via exact traceable counts, never via unvalidated numeric scores.",
            ],
        }
        persist_dna_trace(self.db, payload)
        return payload

    def trace_from_live_news_article(
        self,
        news_id: str,
        requester_id: Optional[str] = None,
        max_related: int = 8,
    ) -> Optional[Dict[str, Any]]:
        """Part 5: Directly trace story origin & dependencies for a Live News article using related stored DB articles."""
        with self.db.connection() as conn:
            target_row = conn.execute("SELECT * FROM live_news_items WHERE id = ?", (news_id,)).fetchone()
            if not target_row:
                return None
            target = dict(target_row)
            other_rows = conn.execute(
                "SELECT * FROM live_news_items WHERE id != ? ORDER BY retrieved_at DESC LIMIT 250",
                (news_id,),
            ).fetchall()

        target_toks = substantive_tokens(f"{target['title']} {target['summary']}")
        scored_ids: List[Tuple[float, str]] = []
        for r in other_rows:
            d = dict(r)
            cand_toks = substantive_tokens(f"{d['title']} {d['summary']}")
            shared = target_toks & cand_toks
            ov = jaccard(target_toks, cand_toks)
            if len(shared) >= 2 and ov >= 0.10:
                scored_ids.append((ov + 0.05 * len(shared), d["id"]))

        scored_ids.sort(key=lambda x: x[0], reverse=True)
        selected_ids = [news_id] + [nid for _, nid in scored_ids[:max_related]]
        return self.create_dna_investigation(
            title=f"Information DNA: {target['title'][:80]}",
            claim_or_story=target["summary"],
            live_news_ids=selected_ids,
            user_id=requester_id,
            source_news_id=news_id,
        )

    def get_investigation(self, inv_id: str, requester_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        return load_dna_trace(self.db, inv_id, requester_id=requester_id)

    def list_investigations(self, requester_id: Optional[str] = None, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        return list_dna_traces(self.db, requester_id=requester_id, page=page, page_size=page_size)

    def add_articles(
        self,
        inv_id: str,
        urls: Optional[List[str]] = None,
        live_news_ids: Optional[List[str]] = None,
        articles: Optional[List[Dict[str, Any]]] = None,
        requester_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_investigation(inv_id, requester_id=requester_id)
        if not existing:
            return None
        prior_raw = [
            {
                "live_news_id": a.get("live_news_id"),
                "title": a["title"],
                "publisher": a["publisher"],
                "text": a["raw_text"],
                "source_url": a.get("source_url"),
                "published_at": a.get("published_at"),
                "updated_at": a.get("updated_at"),
                "retrieved_at": a.get("retrieved_at"),
                "language": a.get("language"),
                "source_type": a.get("source_type"),
                "agency_attribution": a.get("agency_attribution"),
            }
            for a in existing["articles"]
        ]
        ingested, warnings = ingest_article_inputs(self.db, urls=urls, live_news_ids=live_news_ids, articles=prior_raw + (articles or []))
        claims = extract_structured_claims(ingested)
        primary_sources = self._trace_primary_sources(ingested)
        dependencies, cross_lingual_prop, unresolved = self._classify_dependencies(ingested)
        origin = self._discover_origin(ingested, dependencies, primary_sources)
        independence = self._analyze_independence(ingested, dependencies, primary_sources, unresolved)
        timeline = self._build_propagation_timeline(ingested, origin, dependencies)
        graph = self._build_dna_graph(ingested, dependencies, primary_sources, origin)

        existing["updated_at"] = datetime.now(timezone.utc).isoformat()
        existing["status"] = "insufficient_articles" if len(ingested) < 2 else "completed"
        existing["ingestion_warnings"] = existing.get("ingestion_warnings", []) + warnings
        existing["origin_discovery"] = origin
        existing["independence_analysis"] = independence
        existing["articles"] = ingested
        existing["claims"] = claims
        existing["source_dependencies"] = dependencies
        existing["cross_lingual_propagation"] = cross_lingual_prop
        existing["primary_sources"] = primary_sources
        existing["unresolved_relationships"] = unresolved
        existing["timeline"] = timeline
        existing["provenance_graph"] = graph
        existing["summary"] = {
            "origin_status": origin["origin_status"],
            **independence,
            "languages_present": sorted({a["language"] for a in ingested}),
        }
        persist_dna_trace(self.db, existing)
        return existing

    def export_report(self, inv_id: str, fmt: str = "markdown", requester_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        data = self.get_investigation(inv_id, requester_id=requester_id)
        if not data:
            return None
        if fmt == "json":
            return {"format": "json", "investigation_id": inv_id, "content": data}

        od = data["origin_discovery"]
        ind = data["independence_analysis"]
        lines = [
            f"# TruthLens 2.5 — Information DNA Provenance Report: {data['title']}",
            "",
            f"- **Investigation ID:** `{data['id']}`",
            f"- **Created (UTC):** {data['created_at']}",
            f"- **Origin Status:** `{od['origin_status']}`",
            f"- **Origin Summary:** {od['explanation']}",
            f"- **Origin Caveat:** {od['caveat']}",
            "",
            "## 1. Evidence Independence Summary (Traceable Counts Only)",
            f"- Articles Retrieved: **{ind['articles_retrieved']}**",
            f"- Distinct Publishers: **{ind['distinct_publishers']}**",
            f"- Identifiable Original Sources: **{ind['identifiable_original_sources']}**",
            f"- Independent Primary References: **{ind['independent_primary_references']}**",
            f"- Suspected Syndicated / Dependent Reports: **{ind['suspected_syndicated_reports']}**",
            f"- Unresolved Relationships: **{ind['unresolved_relationships']}**",
        ]
        if ind.get("amplification_warning"):
            lines.append(f"- **Warning:** {ind['amplification_warning']}")

        lines.extend(["", "## 2. Propagation Timeline"])
        for tl in data["timeline"]:
            lines.append(f"- **[{tl['timestamp_value'] or 'Unknown'} | {tl['timestamp_type']}]** `{tl['event_type']}` — {tl['summary']}")

        lines.extend(["", "## 3. Source Dependency Classifications (8-Class Taxonomy)"])
        for d in data["source_dependencies"]:
            lines.append(f"- `{d['relationship_type']}` ({d['source_publisher']} -> {d['target_publisher']} | {d['direction_basis']}): {d['explanation']}")

        lines.extend(["", "## 4. Cross-Lingual Propagation (English / Kannada)"])
        if data["cross_lingual_propagation"]:
            for cl in data["cross_lingual_propagation"]:
                lines.append(f"- `{cl['propagation_status']}` ({cl['publisher_a']} [{cl['language_a']}] <-> {cl['publisher_b']} [{cl['language_b']}]): {cl['explanation']}")
        else:
            lines.append("- No cross-lingual EN/KN propagation links in this investigation.")

        lines.extend(["", "## 5. Primary Source References"])
        if data["primary_sources"]:
            for ps in data["primary_sources"]:
                lines.append(f"- **{ps['document_label']}** (`{ps['source_type']}`, cited by {ps['citing_article_count']} article(s))")
        else:
            lines.append("- No explicit primary official documents detected.")

        lines.extend(["", "## 6. Limitations"])
        for lim in data["limitations"]:
            lines.append(f"- {lim}")

        return {"format": "markdown", "investigation_id": inv_id, "content": "\n".join(lines)}

    # ------------------------------------------------------------------
    # 7. TruthLens 2.8 Guided 3-Mode Input Validation, DB Matching & Trace
    # ------------------------------------------------------------------
    def _validate_story_specificity(self, input_mode: str, text: str, entities: Dict[str, Any]) -> Tuple[bool, bool, Optional[str]]:
        """
        Validate that user input contains meaningful, specific story information.
        Returns (valid, is_too_broad, message).
        """
        cleaned = multilingual_service.normalize_text(text or "")
        low = cleaned.lower().strip(" .!?,;:")
        if not cleaned or len(cleaned) < 8:
            return False, True, "Please provide a specific article URL, news article text, or detailed event description."

        if low in BROAD_VAGUE_TOPICS:
            return (
                False,
                True,
                f"Broad topics like '{cleaned}' are insufficient for meaningful provenance tracing. "
                "Please describe a specific event with identifiable people, places, dates, or paste a news article.",
            )

        toks = substantive_tokens(cleaned)
        has_entities = bool(
            (entities.get("organizations") or [])
            or (entities.get("locations") or [])
            or (entities.get("dates") or [])
            or (entities.get("quantities") or [])
        )
        if input_mode == "description":
            if len(toks) < 3 or (len(cleaned) < 22 and not has_entities):
                return (
                    False,
                    True,
                    "Your story description is too broad or short for provenance tracing. "
                    "Avoid generic terms such as 'politics', 'sports', or 'technology'—describe a specific event, location, or claim.",
                )
        elif input_mode == "text":
            if len(toks) < 3 or len(cleaned) < 20:
                return (
                    False,
                    True,
                    "Please paste a complete headline, news excerpt, or full article text (at least 20 characters).",
                )
        return True, False, None

    def preview_story_matches(
        self,
        *,
        input_mode: str,
        url: Optional[str] = None,
        text: Optional[str] = None,
        description: Optional[str] = None,
        publisher: Optional[str] = None,
        published_at: Optional[str] = None,
        manual_fallback_text: Optional[str] = None,
        max_candidates: int = 300,
    ) -> Dict[str, Any]:
        """
        Validate input across the 3 supported modes (`url`, `text`, `description`),
        detect language, extract entities/dates/locations, check TruthLens DB for
        exact vs possible related articles, and warn honestly when records are insufficient.
        """
        mode = (input_mode or "description").strip().lower()
        if mode not in ("url", "text", "description"):
            raise HTTPException(status_code=400, detail="input_mode must be 'url', 'text', or 'description'.")

        url_extraction: Optional[Dict[str, Any]] = None
        effective_title = ""
        effective_text = ""
        effective_url: Optional[str] = None
        effective_publisher = (publisher or "").strip() or None
        effective_published_at = (published_at or "").strip() or None

        if mode == "url":
            if not url or not url.strip():
                return {
                    "input_mode": mode,
                    "valid": False,
                    "is_too_broad": False,
                    "validation_message": "Please enter a valid http(s) news article URL.",
                    "url_extraction": None,
                    "total_matching_articles": 0,
                    "exact_matches": [],
                    "related_matches": [],
                    "sufficient_for_trace": False,
                }
            # Validate URL against SSRF & private hosts FIRST (raises HTTP 400 on loopback/internal)
            cleaned_url = validate_external_url(url.strip())
            effective_url = cleaned_url

            from .multimodal_verification_service import (
                _domain_to_publisher_label,
                multimodal_verification_service,
            )

            domain = _domain_to_publisher_label(cleaned_url)
            effective_publisher = effective_publisher or domain

            if manual_fallback_text and manual_fallback_text.strip():
                effective_text = multilingual_service.normalize_text(manual_fallback_text)
                effective_title = effective_text[:140]
                url_extraction = {
                    "status": "manual_fallback_supplied",
                    "submitted_url": cleaned_url,
                    "final_url": cleaned_url,
                    "publisher": effective_publisher,
                    "published_at": effective_published_at,
                    "title": effective_title,
                    "extracted_char_count": len(effective_text),
                    "reason": None,
                    "manual_fallback_available": True,
                }
            else:
                robots_ok, robots_reason = multimodal_verification_service._check_robots_allowed(cleaned_url)
                if not robots_ok:
                    url_extraction = {
                        "status": "failed",
                        "failure_code": "robots_disallowed",
                        "submitted_url": cleaned_url,
                        "publisher": effective_publisher,
                        "reason": robots_reason or "robots.txt disallows automated fetching.",
                        "manual_fallback_available": True,
                    }
                else:
                    try:
                        resp = safe_http_get(
                            cleaned_url,
                            timeout=9.0,
                            max_redirects=3,
                            headers={"User-Agent": "TruthLens-DNA-Tracer/2.8 (+https://truthlens.local)"},
                        )
                        if resp.status_code >= 400:
                            url_extraction = {
                                "status": "failed",
                                "failure_code": f"http_{resp.status_code}",
                                "submitted_url": cleaned_url,
                                "publisher": effective_publisher,
                                "reason": f"Article page returned HTTP {resp.status_code}. Paste the article text manually to continue.",
                                "manual_fallback_available": True,
                            }
                        else:
                            parsed = multimodal_verification_service._extract_article_from_html(resp.text, str(resp.url))
                            if parsed["paywall_detected"] or len(parsed["extracted_text"]) < 35:
                                url_extraction = {
                                    "status": "failed",
                                    "failure_code": "paywalled_or_unreadable",
                                    "submitted_url": cleaned_url,
                                    "final_url": str(resp.url),
                                    "publisher": effective_publisher,
                                    "reason": "Article appears paywalled or returned insufficient readable text. Paste the article text manually below.",
                                    "manual_fallback_available": True,
                                }
                            else:
                                effective_url = str(resp.url)
                                effective_title = parsed["title"]
                                effective_text = parsed["extracted_text"]
                                effective_published_at = effective_published_at or parsed["published_at"]
                                url_extraction = {
                                    "status": "ok",
                                    "submitted_url": cleaned_url,
                                    "final_url": effective_url,
                                    "publisher": effective_publisher,
                                    "title": effective_title,
                                    "published_at": effective_published_at,
                                    "extracted_char_count": len(effective_text),
                                    "extracted_excerpt": effective_text[:360],
                                    "manual_fallback_available": True,
                                }
                    except HTTPException:
                        raise
                    except Exception as exc:
                        url_extraction = {
                            "status": "failed",
                            "failure_code": "unreachable",
                            "submitted_url": cleaned_url,
                            "publisher": effective_publisher,
                            "reason": f"Could not access article URL ({type(exc).__name__}). You can paste the article text manually below.",
                            "manual_fallback_available": True,
                        }

            if url_extraction and url_extraction["status"] == "failed":
                # Check if exact canonical URL already exists in local TruthLens DB before giving up
                norm_u = canonical_url(cleaned_url)
                with self.db.connection() as conn:
                    rows = conn.execute(
                        "SELECT id, title, summary, publisher, source_url, published_at, language FROM live_news_items ORDER BY retrieved_at DESC LIMIT ?",
                        (max_candidates,),
                    ).fetchall()
                existing_hit = None
                for r in rows:
                    rd = dict(r)
                    if rd.get("source_url") and canonical_url(rd["source_url"]) == norm_u:
                        existing_hit = rd
                        break
                if existing_hit:
                    effective_title = existing_hit["title"]
                    effective_text = f"{existing_hit['title']}. {existing_hit.get('summary') or ''}".strip()
                    effective_publisher = existing_hit["publisher"]
                    effective_published_at = existing_hit.get("published_at")
                    url_extraction["status"] = "loaded_from_database"
                    url_extraction["title"] = effective_title
                    url_extraction["reason"] = "Live URL could not be fetched directly, so TruthLens loaded the existing archived copy from the local database."
                else:
                    return {
                        "input_mode": mode,
                        "valid": False,
                        "is_too_broad": False,
                        "validation_message": url_extraction["reason"],
                        "url_extraction": url_extraction,
                        "detected_language": {"code": "unknown", "name": "Unknown"},
                        "extracted_entities": {},
                        "total_database_articles_scanned": len(rows),
                        "exact_matches": [],
                        "related_matches": [],
                        "total_matching_articles": 0,
                        "sufficient_for_trace": False,
                        "warning": url_extraction["reason"],
                    }

        elif mode == "text":
            effective_text = multilingual_service.normalize_text(text or "")
            first_line = (effective_text.splitlines()[0] if effective_text else "").strip()
            effective_title = first_line[:140] if first_line else effective_text[:140]
        else:
            effective_text = multilingual_service.normalize_text(description or "")
            effective_title = effective_text[:140]

        det_lang = multilingual_service.detect_language(effective_text)
        entities = claim_service.extract_entities(effective_text)
        is_valid, is_too_broad, val_msg = self._validate_story_specificity(mode, effective_text, entities)
        if not is_valid:
            return {
                "input_mode": mode,
                "valid": False,
                "is_too_broad": is_too_broad,
                "validation_message": val_msg,
                "url_extraction": url_extraction,
                "detected_language": det_lang,
                "extracted_entities": entities,
                "total_database_articles_scanned": 0,
                "exact_matches": [],
                "related_matches": [],
                "total_matching_articles": 0,
                "sufficient_for_trace": False,
                "warning": val_msg,
            }

        # Match against stored `live_news_items` distinguishing exact vs related stories (EN + KN + Code-Mixed)
        q_full = f"{effective_title} {effective_text}".strip()
        q_toks = substantive_tokens(q_full)
        q_shingles = shingles(q_full, 4)
        q_canon_ents = article_canonical_entities({"title": effective_title, "raw_text": effective_text})
        q_canon_url = canonical_url(effective_url) if effective_url else None

        with self.db.connection() as conn:
            db_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, title, summary, publisher, source_url, published_at, retrieved_at, language, category FROM live_news_items ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT ?",
                    (max_candidates,),
                ).fetchall()
            ]

        exact_matches: List[Dict[str, Any]] = []
        related_scored: List[Tuple[float, Dict[str, Any]]] = []

        for r in db_rows:
            cand_text = f"{r.get('title') or ''}. {r.get('summary') or ''}".strip()
            cand_toks = substantive_tokens(cand_text)
            cand_shingles = shingles(cand_text, 4)
            cand_canon_ents = article_canonical_entities({"title": r.get("title") or "", "raw_text": cand_text})
            cand_canon_u = canonical_url(r.get("source_url")) if r.get("source_url") else None

            sh_sim = jaccard(q_shingles, cand_shingles) if (len(q_shingles) >= 3 and len(cand_shingles) >= 3) else 0.0
            title_sim = jaccard(substantive_tokens(effective_title), substantive_tokens(r.get("title") or ""))
            shared_toks = q_toks & cand_toks
            shared_ents = q_canon_ents & cand_canon_ents
            tok_ov = jaccard(q_toks, cand_toks)
            is_cross_ling = (
                det_lang["code"] != (r.get("language") or "en")
                and det_lang["code"] in ("en", "kn", "mixed")
                and (r.get("language") or "en") in ("en", "kn", "mixed")
            )

            base_item = {
                "id": r["id"],
                "title": r["title"],
                "publisher": r["publisher"],
                "language": r.get("language") or "en",
                "published_at": r.get("published_at"),
                "retrieved_at": r.get("retrieved_at"),
                "source_url": r.get("source_url"),
                "shared_entities": sorted(shared_ents)[:6],
                "shared_tokens": sorted(shared_toks)[:6],
                "is_cross_lingual": is_cross_ling,
            }

            if (q_canon_url and cand_canon_u and q_canon_url == cand_canon_u) or sh_sim >= 0.45 or title_sim >= 0.72:
                exact_matches.append(
                    {
                        **base_item,
                        "match_type": "exact_match",
                        "match_reason": (
                            "Exact canonical URL match in TruthLens database."
                            if (q_canon_url and cand_canon_u and q_canon_url == cand_canon_u)
                            else f"High headline/text similarity ({max(sh_sim, title_sim):.2f})."
                        ),
                    }
                )
            elif (
                (len(shared_toks) >= 2 and tok_ov >= 0.07)
                or (len(shared_ents) >= 2)
                or (len(shared_ents) >= 1 and len(shared_toks) >= 1)
                or (is_cross_ling and len(shared_ents) >= 1)
            ):
                score = tok_ov + 0.08 * len(shared_toks) + 0.22 * len(shared_ents)
                related_scored.append(
                    (
                        score,
                        {
                            **base_item,
                            "match_type": "possible_related_story",
                            "match_reason": (
                                f"Cross-lingual entity match ({', '.join(sorted(shared_ents)[:3])})."
                                if is_cross_ling and shared_ents
                                else (
                                    f"Matched entities ({', '.join(sorted(shared_ents)[:3])}) & {len(shared_toks)} shared term(s)."
                                    if shared_ents
                                    else f"Shared {len(shared_toks)} story term(s) ({', '.join(sorted(shared_toks)[:4])})."
                                )
                            ),
                        },
                    )
                )

        related_scored.sort(key=lambda x: x[0], reverse=True)
        related_matches = [it for _, it in related_scored[:12]]
        total_matched = len(exact_matches) + len(related_matches)

        # Determine if enough articles exist for meaningful provenance comparison
        participating_articles = total_matched + (0 if (mode == "description" or exact_matches) else 1)
        sufficient = participating_articles >= 2
        warning: Optional[str] = None
        if total_matched == 0:
            warning = (
                "No matching articles were found in the current TruthLens database for this story. "
                "Information DNA requires relevant stored articles to trace propagation and will never fabricate provenance relationships."
            )
        elif not sufficient:
            warning = (
                f"Only {participating_articles} article is available for this story. "
                "At least 2 articles are required to compare publishers, detect syndication, or establish propagation order."
            )

        return {
            "input_mode": mode,
            "valid": True,
            "is_too_broad": False,
            "validation_message": "Input validated.",
            "effective_title": effective_title,
            "effective_text": effective_text,
            "effective_url": effective_url,
            "effective_publisher": effective_publisher,
            "effective_published_at": effective_published_at,
            "url_extraction": url_extraction,
            "detected_language": det_lang,
            "extracted_entities": entities,
            "total_database_articles_scanned": len(db_rows),
            "exact_matches": exact_matches[:6],
            "exact_match_count": len(exact_matches),
            "related_matches": related_matches,
            "related_match_count": len(related_matches),
            "total_matching_articles": total_matched,
            "sufficient_for_trace": sufficient,
            "warning": warning,
        }

    def trace_story_from_input(
        self,
        *,
        input_mode: str,
        url: Optional[str] = None,
        text: Optional[str] = None,
        description: Optional[str] = None,
        publisher: Optional[str] = None,
        published_at: Optional[str] = None,
        manual_fallback_text: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        TruthLens 2.8 Unified 3-Mode Information DNA Trace Runner.
        Validates input, matches stored DB articles, and executes real provenance tracing
        (never fabricating results when input is vague or matching DB records are absent).
        """
        preview = self.preview_story_matches(
            input_mode=input_mode,
            url=url,
            text=text,
            description=description,
            publisher=publisher,
            published_at=published_at,
            manual_fallback_text=manual_fallback_text,
        )

        if preview["is_too_broad"]:
            raise HTTPException(status_code=400, detail=preview["validation_message"])

        if input_mode == "url" and preview.get("url_extraction", {}).get("status") == "failed":
            return {
                "status": "url_extraction_failed",
                "is_demonstration_data": False,
                "preview": preview,
                "origin_discovery": {
                    "origin_status": "ORIGIN_NOT_ESTABLISHED",
                    "explanation": preview["validation_message"],
                    "caveat": "Paste the article text manually or switch to Article Text mode to trace provenance.",
                },
            }

        if not preview["valid"]:
            raise HTTPException(status_code=400, detail=preview["validation_message"] or "Invalid Information DNA input.")

        matched_ids: List[str] = []
        for m in preview["exact_matches"] + preview["related_matches"]:
            if m["id"] not in matched_ids:
                matched_ids.append(m["id"])
        matched_ids = matched_ids[:10]

        submitted_articles: List[Dict[str, Any]] = []
        if input_mode in ("url", "text") and not preview["exact_matches"]:
            submitted_articles.append(
                {
                    "title": preview["effective_title"] or "Submitted Article",
                    "publisher": preview["effective_publisher"] or ("Submitted URL" if input_mode == "url" else "User Submitted Article"),
                    "text": preview["effective_text"],
                    "source_url": preview["effective_url"],
                    "published_at": preview["effective_published_at"],
                    "language": preview["detected_language"]["code"],
                    "source_type": "news_article",
                }
            )

        if not matched_ids and not submitted_articles:
            return {
                "status": "insufficient_database_records",
                "is_demonstration_data": False,
                "preview": preview,
                "origin_discovery": {
                    "origin_status": "ORIGIN_NOT_ESTABLISHED",
                    "origin_article_id": None,
                    "origin_publisher": None,
                    "origin_url": None,
                    "origin_timestamp": None,
                    "explanation": preview["warning"],
                    "caveat": "TruthLens never fabricates articles, timestamps, or provenance relationships when no matching database records exist.",
                },
                "independence_analysis": {
                    "articles_retrieved": 0,
                    "distinct_publishers": 0,
                    "identifiable_original_sources": 0,
                    "independent_primary_references": 0,
                    "suspected_syndicated_reports": 0,
                    "unresolved_relationships": 0,
                    "amplification_warning": preview["warning"],
                },
                "articles": [],
                "timeline": [],
                "source_dependencies": [],
                "cross_lingual_propagation": [],
                "primary_sources": [],
                "unresolved_relationships": [],
                "provenance_graph": {"nodes": [], "edges": []},
                "limitations": [
                    preview["warning"] or "Insufficient matching database records.",
                    "Information DNA results depend strictly on the articles currently stored in the TruthLens database.",
                ],
            }

        res = self.create_dna_investigation(
            title=f"Information DNA: {(preview['effective_title'] or 'Story Trace')[:90]}",
            claim_or_story=(preview["effective_text"] or "")[:600],
            live_news_ids=matched_ids,
            articles=submitted_articles,
            user_id=user_id,
        )
        res["is_demonstration_data"] = False
        res["preview"] = {
            "input_mode": preview["input_mode"],
            "detected_language": preview["detected_language"],
            "extracted_entities": preview["extracted_entities"],
            "total_database_articles_scanned": preview["total_database_articles_scanned"],
            "exact_match_count": preview["exact_match_count"],
            "related_match_count": preview["related_match_count"],
            "total_matching_articles": preview["total_matching_articles"],
            "sufficient_for_trace": preview["sufficient_for_trace"],
            "warning": preview["warning"],
            "url_extraction": preview["url_extraction"],
        }
        return res


information_dna_service = InformationDnaService()
