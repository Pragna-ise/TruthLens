"""
TruthLens 2.0 Source Validation, Lineage & Evidence Independence Service (Part 6.2 & 6.5)
-----------------------------------------------------------------------------------------
Classifies evidence publishers transparently without treating any single source type
as infallible, tracks source lineage/syndication duplication, and evaluates temporal validity.
"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from .multilingual_service import multilingual_service

# Transparent source category metadata (prioritized, never treated as infallible)
SOURCE_CATEGORY_SPECS: Dict[str, Dict[str, Any]] = {
    "primary_document": {
        "label": "Primary Document / Official Statistics",
        "priority_rank": 1,
        "base_weight": 0.92,
        "caveat": "Primary statutory/statistical record; verify date range and methodological scope.",
    },
    "official_government": {
        "label": "Official Government Disclosure / Advisory",
        "priority_rank": 2,
        "base_weight": 0.84,
        "caveat": "Official government statement; authoritative for statutory policy/orders, but must be corroborated alongside independent reporting on contested matters.",
    },
    "independent_fact_check": {
        "label": "Independent Fact-Checking Organization (IFCN)",
        "priority_rank": 3,
        "base_weight": 0.88,
        "caveat": "Independent fact-checking analysis; review cited primary documents directly.",
    },
    "wire_and_journalism": {
        "label": "Wire Agency / Established Journalism",
        "priority_rank": 4,
        "base_weight": 0.80,
        "caveat": "News wire or journalistic reporting; check for syndication duplicates sharing the same wire dispatch.",
    },
    "research_publication": {
        "label": "Research / Institutional Publication",
        "priority_rank": 5,
        "base_weight": 0.85,
        "caveat": "Subject-matter research publication; verify peer-review status and applicability.",
    },
    "unclassified_web": {
        "label": "External Web Source",
        "priority_rank": 6,
        "base_weight": 0.50,
        "caveat": "Unclassified external source; requires corroboration.",
    },
}

KNOWN_DOMAIN_CATEGORIES: Dict[str, str] = {
    "data.gov.in": "primary_document",
    "ncrb.gov.in": "primary_document",
    "sci.gov.in": "primary_document",
    "rbi.org.in": "primary_document",
    "eci.gov.in": "primary_document",
    "isro.gov.in": "primary_document",
    "nta.ac.in": "primary_document",
    "pib.gov.in": "official_government",
    "ksp.karnataka.gov.in": "official_government",
    "karnataka.gov.in": "official_government",
    "boomlive.in": "independent_fact_check",
    "altnews.in": "independent_fact_check",
    "factly.in": "independent_fact_check",
    "vishvasnews.com": "independent_fact_check",
    "thequint.com": "independent_fact_check",
    "ptinews.com": "wire_and_journalism",
    "aninews.in": "wire_and_journalism",
    "reuters.com": "wire_and_journalism",
    "apnews.com": "wire_and_journalism",
    "thehindu.com": "wire_and_journalism",
    "indianexpress.com": "wire_and_journalism",
}


class SourceValidationService:
    """Validates evidence metadata, categorizes publishers, and tracks source independence."""

    def classify_source(self, publisher: str, url: Optional[str] = None, explicit_category: Optional[str] = None) -> Dict[str, Any]:
        if explicit_category and explicit_category in SOURCE_CATEGORY_SPECS:
            cat = explicit_category
        else:
            cat = "unclassified_web"
            domain = ""
            if url:
                try:
                    domain = urlparse(url).netloc.lower().lstrip("www.")
                except Exception:
                    domain = ""
            for known_dom, known_cat in KNOWN_DOMAIN_CATEGORIES.items():
                if domain == known_dom or domain.endswith("." + known_dom):
                    cat = known_cat
                    break
            if cat == "unclassified_web":
                pub_l = (publisher or "").lower()
                if any(k in pub_l for k in ("data.gov", "ncrb", "supreme court", "nta", "rbi", "isro", "gazette")):
                    cat = "primary_document"
                elif any(k in pub_l for k in ("pib", "police", "cid", "ministry", "government", "commissionerate")):
                    cat = "official_government"
                elif any(k in pub_l for k in ("boom", "alt news", "factly", "vishvas", "fact check", "claimreview", "quint")):
                    cat = "independent_fact_check"
                elif any(k in pub_l for k in ("pti", "ani", "reuters", "press trust", "wire")):
                    cat = "wire_and_journalism"
                elif any(k in pub_l for k in ("university", "journal", "institute", "study", "paper")):
                    cat = "research_publication"

        spec = SOURCE_CATEGORY_SPECS[cat]
        return {
            "source_category": cat,
            "category_label": spec["label"],
            "priority_rank": spec["priority_rank"],
            "base_weight": spec["base_weight"],
            "source_caveat": spec["caveat"],
        }

    def parse_year(self, date_str: Optional[str]) -> Optional[int]:
        if not date_str:
            return None
        m = re.search(r"\b(19|20)\d{2}\b", str(date_str))
        return int(m.group(0)) if m else None

    def verify_citation_metadata(self, passage: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate citation provenance, URL structure, publication date parseability, and source freshness.
        Never fabricates missing URLs or publication dates.
        """
        url = (passage.get("source_url") or "").strip()
        pub_date = (passage.get("publication_date") or "").strip()
        doc_ref = (passage.get("document_ref") or "").strip()

        url_valid = False
        domain = None
        if url:
            try:
                p = urlparse(url)
                if p.scheme in ("http", "https") and p.netloc and "." in p.netloc:
                    url_valid = True
                    domain = p.netloc.lower().lstrip("www.")
            except Exception:
                url_valid = False

        if url_valid:
            citation_status = "verified_public_url"
        elif doc_ref:
            citation_status = "local_archive_reference"
        else:
            citation_status = "missing_citation"

        pid = str(passage.get("passage_id") or "")
        if pid.startswith("WIKI-"):
            excerpt_provenance = "wikimedia_rest_api"
        elif pid.startswith("NEWS-"):
            excerpt_provenance = "rss_feed_summary"
        elif pid.startswith(("GFC-", "EXT-")):
            excerpt_provenance = "external_factcheck_api"
        elif doc_ref:
            excerpt_provenance = "local_verified_archive"
        else:
            excerpt_provenance = "unverified_external_excerpt"

        year = self.parse_year(pub_date)
        current_year = datetime.now().year
        if year is None:
            freshness = "undated"
        elif current_year - year <= 1:
            freshness = "recent"
        else:
            freshness = "historical"

        return {
            "citation_status": citation_status,
            "excerpt_provenance": excerpt_provenance,
            "has_valid_url": url_valid,
            "domain": domain,
            "publication_date_display": pub_date if pub_date else "unknown",
            "publication_year": year,
            "date_validated": year is not None,
            "source_freshness": freshness,
        }

    def verify_live_excerpt(self, url: str, excerpt_snippet: str) -> Dict[str, Any]:
        """
        Safely verify whether a public URL is reachable (SSRF-safe per-hop) and contains
        key substantive words from the cited excerpt. Never fabricates missing text.
        """
        from ..core.security import safe_http_get

        try:
            resp = safe_http_get(url, timeout=6.0, max_redirects=3)
            if resp.status_code >= 400:
                return {"reachable": False, "http_status": resp.status_code, "excerpt_found": False, "status": "url_unreachable"}
            body_low = (resp.text or "")[:300_000].lower()
            words = [w for w in multilingual_service.tokenize(excerpt_snippet) if len(w) >= 4][:10]
            matched = sum(1 for w in words if w in body_low)
            ratio = matched / max(1, len(words))
            return {
                "reachable": True,
                "http_status": resp.status_code,
                "final_url": str(resp.url),
                "excerpt_overlap_ratio": round(ratio, 3),
                "excerpt_found": ratio >= 0.55,
                "status": "excerpt_verified_in_source" if ratio >= 0.55 else "url_reachable_excerpt_partial",
            }
        except Exception as exc:
            return {"reachable": False, "excerpt_found": False, "status": "verification_failed", "reason": type(exc).__name__}

    def check_temporal_validity(
        self,
        claim_dates: List[str],
        evidence_date: Optional[str],
        evidence_text: str = "",
    ) -> Dict[str, Any]:
        ev_year = self.parse_year(evidence_date)
        claim_years = [self.parse_year(d) for d in claim_dates if self.parse_year(d)]
        old_media_cues = any(
            cue in (evidence_text or "").lower()
            for cue in ("old video", "recycled", "from 2019", "from 2020", "from 2021", "from 2022", "archived footage", "outdated", "previous year")
        )
        if old_media_cues:
            return {
                "temporal_status": "outdated_or_recycled",
                "is_temporally_valid": True,
                "note": "Evidence indicates the circulating claim/media recycles older or outdated material.",
            }
        if claim_years and ev_year:
            max_claim_yr = max(claim_years)
            if abs(max_claim_yr - ev_year) >= 2:
                return {
                    "temporal_status": "year_mismatch",
                    "is_temporally_valid": False,
                    "note": f"Claim references year {max_claim_yr}, whereas evidence is dated {ev_year}.",
                }
        return {
            "temporal_status": "aligned",
            "is_temporally_valid": True,
            "note": f"Evidence dated {evidence_date or 'unspecified'} is temporally compatible.",
        }

    def assess_evidence_independence(self, passages: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Detect duplicate/syndicated reporting across retrieved passages so repetitions of the
        same primary source or wire dispatch are NOT counted as independent corroboration.
        """
        clusters: List[Dict[str, Any]] = []
        annotated: List[Dict[str, Any]] = []

        for p in passages:
            tokens = set(multilingual_service.tokenize(p.get("excerpt", "")))
            doc_ref = (p.get("document_ref") or "").strip().lower()
            url = (p.get("source_url") or "").strip().lower()
            pub = (p.get("publisher") or "").strip().lower()

            matched_cluster = None
            match_reason = None

            for cl in clusters:
                # 1. Exact shared document reference or canonical URL
                if doc_ref and doc_ref in cl["doc_refs"]:
                    matched_cluster = cl
                    match_reason = "same_document_reference"
                    break
                if url and len(url) > 25 and url in cl["urls"]:
                    matched_cluster = cl
                    match_reason = "same_source_url"
                    break
                # 2. High lexical overlap (syndicated wire copy / duplicate report)
                if tokens and cl["token_sets"]:
                    max_jacc = max(
                        len(tokens & ts) / max(1, len(tokens | ts))
                        for ts in cl["token_sets"]
                    )
                    if max_jacc >= 0.68:
                        matched_cluster = cl
                        match_reason = f"high_text_overlap({max_jacc:.2f})"
                        break
                # 3. Same publisher covering the exact same event/claim
                if pub and pub in cl["publishers"] and p.get("related_event") and p.get("related_event") in cl["events"]:
                    matched_cluster = cl
                    match_reason = "same_publisher_same_event"
                    break

            item = dict(p)
            if matched_cluster is None:
                cluster_id = f"LIN_{len(clusters) + 1:02d}"
                clusters.append(
                    {
                        "cluster_id": cluster_id,
                        "origin_passage_id": p.get("passage_id"),
                        "origin_publisher": p.get("publisher"),
                        "doc_refs": {doc_ref} if doc_ref else set(),
                        "urls": {url} if url else set(),
                        "publishers": {pub} if pub else set(),
                        "events": {p.get("related_event")} if p.get("related_event") else set(),
                        "token_sets": [tokens],
                        "member_ids": [p.get("passage_id")],
                    }
                )
                item["lineage_cluster_id"] = cluster_id
                item["is_independent_source"] = True
                item["duplication_reason"] = None
            else:
                matched_cluster["member_ids"].append(p.get("passage_id"))
                if doc_ref:
                    matched_cluster["doc_refs"].add(doc_ref)
                if url:
                    matched_cluster["urls"].add(url)
                if pub:
                    matched_cluster["publishers"].add(pub)
                matched_cluster["token_sets"].append(tokens)
                item["lineage_cluster_id"] = matched_cluster["cluster_id"]
                item["is_independent_source"] = False
                item["duplication_reason"] = match_reason

            annotated.append(item)

        summary = {
            "total_passages": len(annotated),
            "independent_source_clusters": len(clusters),
            "duplicated_or_dependent_passages": len(annotated) - len(clusters),
            "clusters": [
                {
                    "cluster_id": c["cluster_id"],
                    "origin_passage_id": c["origin_passage_id"],
                    "origin_publisher": c["origin_publisher"],
                    "member_count": len(c["member_ids"]),
                    "member_passage_ids": c["member_ids"],
                }
                for c in clusters
            ],
        }
        return annotated, summary


source_validation_service = SourceValidationService()
