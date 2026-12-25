"""
TruthLens 2.6 Strict Database-Only Claim Verification Engine (Priority One)
---------------------------------------------------------------------------
MANDATORY INTEGRITY GUARANTEES:
  1. Compares a newly ingested or selected news article ONLY against OTHER eligible
     articles already stored in `live_news_items`.
  2. NEVER invokes external web search, Wikipedia, Google Fact Check API, or LLM-invented evidence.
  3. NEVER uses the article itself, exact duplicates, or unverified anonymous community reports
     as supporting evidence.
  4. Extracts structured claims (subject, predicate, object, entities, dates, reporting periods,
     quantities, locations, attributions/quotes, uncertainty/conditional wording) and separates
     factual assertions from opinions, predictions, questions, and satire.
  5. Distinguishes six discrepancy types explicitly:
       - genuine_contradiction
       - updated_report
       - different_reporting_period
       - different_measurement_method
       - minor_numerical_discrepancy
       - incomplete_context_apparent_contradiction
  6. Prevents circular & syndicated double-counting via Information DNA pair-dependency
     clustering across both target-candidate AND candidate-candidate pairs, reporting
     exact `independent_reporting_paths_count` and never inventing independence.
  7. Outputs ONLY the exact 6 required database-only verdicts:
       - SUPPORTED BY DATABASE REPORTS
       - CONTRADICTED BY DATABASE REPORTS
       - MIXED DATABASE EVIDENCE
       - INSUFFICIENT DATABASE EVIDENCE
       - OPINION / NOT OBJECTIVELY VERIFIABLE
       - OUTDATED OR MISSING CONTEXT
  8. Never equates "Not found in the database" with "False"; preserves exact wording:
       "No sufficient matching evidence found in the current TruthLens database."
  9. Guarantees full evidence traceability (`article_id`, `publisher`, `published_at`,
     `retrieved_at`, `source_url`, verbatim `relevant_excerpt`, `matched_claim`,
     `evidence_relationship`, `source_independence_classification`).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from ..db.database import TruthLensDatabase, db
from .article_provenance_utils import (
    CORRECTION_MARKERS,
    HEDGE_MARKERS,
    article_canonical_entities,
    canonical_url,
    detect_agency,
    extract_citations_and_docs,
    extract_quotes,
    extract_reporting_period,
    jaccard,
    parse_iso_dt,
    parse_quantity,
    shingles,
    substantive_tokens,
)
from .claim_service import claim_service
from .information_dna_service import information_dna_service
from .multilingual_service import multilingual_service

DB_VERDICT_SUPPORTED = "SUPPORTED BY DATABASE REPORTS"
DB_VERDICT_CONTRADICTED = "CONTRADICTED BY DATABASE REPORTS"
DB_VERDICT_MIXED = "MIXED DATABASE EVIDENCE"
DB_VERDICT_INSUFFICIENT = "INSUFFICIENT DATABASE EVIDENCE"
DB_VERDICT_OPINION = "OPINION / NOT OBJECTIVELY VERIFIABLE"
DB_VERDICT_OUTDATED_CONTEXT = "OUTDATED OR MISSING CONTEXT"

DB_COVERAGE_DISCLAIMER = (
    "Database-only verification compared this article exclusively against eligible news articles currently "
    "stored in the local TruthLens database. Absence of matching database reports does NOT mean a claim is false, "
    "and TruthLens has not searched the entire internet."
)
DB_INSUFFICIENT_MESSAGE = "No sufficient matching evidence found in the current TruthLens database."

REFUTATION_CUES = (
    "false", "fake", "hoax", "refuted", "denied", "denies", "debunked",
    "baseless", "fabricated", "not true", "no such", "did not", "has not",
    "never", "unfounded", "clarifies", "clarified", "dismissed", "rejected",
    "incorrect", "misleading claim", "no plan to", "has not banned", "not cancelled",
    "ಸುಳ್ಳು", "ನಿರಾಕರಿಸಿದೆ", "ರದ್ದುಗೊಳಿಸಿಲ್ಲ", "ಆಧಾರರಹಿತ", "ನಿಷೇಧಿಸಿಲ್ಲ",
)
OUTDATED_CUES = (
    "old video", "recycled", "archived footage", "outdated", "from 2019",
    "from 2020", "from 2021", "from 2022", "old clip", "years ago",
    "ಹಳೆಯ ವೀಡಿಯೊ", "ಹಳೆಯ ವರದಿ",
)
VISUAL_MISATTRIBUTION_DEBUNK_CUES = (
    "visuals from", "video falsely", "clip falsely", "footage falsely",
    "photo falsely", "image falsely", "falsely viral as", "falsely shared as",
    "unrelated video", "unrelated clip", "unrelated visuals",
)
UPDATE_REVISION_CUES = (
    "revised", "updated", "rose to", "increased to", "now stands at",
    "up from", "down from", "earlier reported", "previously reported",
    "subsequently", "corrected to", "amended to", "latest tally", "final count",
    "ಪರಿಷ್ಕೃತ", "ತಿದ್ದುಪಡಿ", "ಈ ಹಿಂದೆ ವರದಿಯಾಗಿದ್ದ",
)
MEASUREMENT_ESTIMATE_CUES = (
    "estimated", "provisional", "preliminary", "projected", "unofficial",
    "approximate", "roughly", "around", "survey estimate", "sample estimate",
    "retail", "gross", "unadjusted", "ಅಂದಾಜು", "ಪ್ರಾಥಮಿಕ",
)
MEASUREMENT_CONFIRMED_CUES = (
    "confirmed", "audited", "verified tally", "final figure", "official census",
    "wholesale", "net", "seasonally adjusted", "actual", "ದೃಢಪಟ್ಟ", "ಅಧಿಕೃತ ಲೆಕ್ಕ",
)
SCOPE_QUALIFIER_CUES = (
    "only for", "eligible", "capped at", "subject to", "except", "excluding",
    "selected", "targeted", "partial", "bpl", "low-income", "pilot",
    "certain categories", "conditional", "under review", "not blanket",
    "ಅರ್ಹ", "ಮಾತ್ರ", "ಷರತ್ತು", "ಆಯ್ದ",
)
CONDITIONAL_UNCERTAINTY_CUES = (
    *HEDGE_MARKERS,
    "if approved", "subject to", "may be", "might be", "could be",
    "provisional", "likely", "proposed", "under consideration", "draft",
)
GENERIC_LOCATIONS = {"india", "ಭಾರತ"}
GENERIC_ORGS = {"government", "state government", "central government", "ಸರ್ಕಾರ"}
GENERIC_OFFICE_TOKENS = {
    "chief", "minister", "chief minister", "prime", "prime minister", "governor",
    "president", "leader", "party", "political", "former", "current", "official",
    "government", "state", "centre", "center", "court", "police", "people",
    "ಮುಖ್ಯಮಂತ್ರಿ", "ಪ್ರಧಾನಿ", "ಸಚಿವ", "ನಾಯಕ",
}
CITY_TOKENS = {
    "bengaluru", "bangalore", "karnataka", "delhi", "new delhi", "mumbai",
    "chennai", "kerala", "wayanad", "mysuru", "mandya", "hyderabad", "kolkata",
    "punjab", "chhattisgarh", "jammu", "kashmir", "maharashtra", "gujarat",
    "ಬೆಂಗಳೂರು", "ಕರ್ನಾಟಕ", "ವಯನಾಡ್", "ದೆಹಲಿ",
}


def _normalize_parent_org(publisher: str) -> str:
    low = (publisher or "unknown").strip().lower()
    if low.startswith("the hindu"):
        return "the hindu group"
    if "indian express" in low:
        return "indian express group"
    if "oneindia" in low:
        return "oneindia"
    if "bbc" in low:
        return "bbc"
    if "google news" in low:
        return "google news (aggregator)"
    if "alt news" in low or "altnews" in low:
        return "alt news"
    if "factly" in low:
        return "factly"
    if "pib" in low or "press information bureau" in low:
        return "press information bureau (pib)"
    return low


def _extract_best_excerpt(raw_text: str, claim_text: str, max_len: int = 260) -> str:
    """Return verbatim highest-overlap sentence from the stored article (NEVER fabricated)."""
    norm = multilingual_service.normalize_text(raw_text)
    if not norm:
        return ""
    sents = [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+", norm) if len(s.strip()) >= 8]
    if not sents:
        return norm[:max_len]
    c_toks = substantive_tokens(claim_text)
    best_s = sents[0]
    best_score = -1.0
    for s in sents:
        s_toks = substantive_tokens(s)
        ov = len(c_toks & s_toks)
        if ov > best_score:
            best_score = ov
            best_s = s
    return best_s[:max_len]


def _extract_object_clause(stmt: str, predicate: Optional[str]) -> str:
    if predicate:
        idx = stmt.lower().find(predicate.lower())
        if idx != -1:
            after = stmt[idx + len(predicate):].strip(" :,-")
            if len(after) >= 4:
                return after[:180]
    return stmt[:180]


def _extract_all_quantities(text: str) -> List[Dict[str, Any]]:
    """Extract all parsed quantities with normalized dimensions to prevent cross-unit false matches."""
    out: List[Dict[str, Any]] = []
    # Split clauses so multiple figures in a sentence are preserved
    chunks = re.split(r"[,;]|\band\b|\bvs\b|\bversus\b", text or "")
    seen: Set[str] = set()
    for ch in [text] + chunks:
        q = parse_quantity(ch)
        if q and q["raw_match"] not in seen:
            seen.add(q["raw_match"])
            out.append(q)
    return out


def _detect_headline_body_mismatch(title: str, summary: str) -> Optional[Dict[str, Any]]:
    """Detect misleading headline exaggerating or contradicting its own body summary."""
    t_norm = multilingual_service.normalize_text(title)
    s_norm = multilingual_service.normalize_text(summary)
    if not t_norm or not s_norm or t_norm.lower() == s_norm.lower():
        return None
    t_low = t_norm.lower()
    s_low = s_norm.lower()
    t_ents = claim_service.extract_entities(t_norm)
    s_ents = claim_service.extract_entities(s_norm)

    # Case A: Headline asserts universal/blanket claim while body adds restrictive eligibility/scope qualifiers
    t_univ = bool(t_ents.get("universal_quantifiers"))
    s_qual = any(q in s_low for q in SCOPE_QUALIFIER_CUES)
    if t_univ and s_qual and not any(q in t_low for q in SCOPE_QUALIFIER_CUES):
        return {
            "discrepancy_classification": "incomplete_context_apparent_contradiction",
            "rationale": (
                f"Headline uses blanket wording ({t_ents['universal_quantifiers'][:2]}) while the article body "
                "contains restrictive scope/eligibility qualifiers."
            ),
            "headline_excerpt": t_norm[:180],
            "body_excerpt": s_norm[:220],
        }

    # Case B: Headline omits negation/denial present in body ("X banned Y" vs body "officials have not banned Y / only proposed")
    t_neg = bool(t_ents.get("negation_cues"))
    s_neg = bool(s_ents.get("negation_cues"))
    if (not t_neg) and s_neg and any(c in s_low for c in ("not banned", "no ban", "has not", "did not", "denied", "only proposed", "clarified")):
        return {
            "discrepancy_classification": "incomplete_context_apparent_contradiction",
            "rationale": "Headline asserts an unqualified action while the article body explicitly notes a denial, caveat, or non-final proposal.",
            "headline_excerpt": t_norm[:180],
            "body_excerpt": s_norm[:220],
        }

    # Case C: Headline states materially different figure from body without update explanation
    t_qty = parse_quantity(t_norm)
    s_qty = parse_quantity(s_norm)
    if t_qty and s_qty and t_qty["dimension"] == s_qty["dimension"]:
        rel = abs(t_qty["normalized_value"] - s_qty["normalized_value"]) / max(1.0, max(abs(t_qty["normalized_value"]), abs(s_qty["normalized_value"])))
        if rel > 0.15 and not any(u in s_low for u in UPDATE_REVISION_CUES):
            return {
                "discrepancy_classification": "incomplete_context_apparent_contradiction",
                "rationale": (
                    f"Headline figure ({t_qty['raw_match']}) diverges materially from article body figure "
                    f"({s_qty['raw_match']}) without an explicit update note."
                ),
                "headline_excerpt": t_norm[:180],
                "body_excerpt": s_norm[:220],
            }
    return None


def _detect_pub_vs_event_date_gap(published_at: Optional[str], text: str) -> Optional[str]:
    """Detect when a recent article presents an older year's event without noting archival status."""
    pub_dt = parse_iso_dt(published_at)
    if not pub_dt:
        return None
    years = [int(y) for y in re.findall(r"\b(20\d{2})\b", text or "")]
    if not years:
        return None
    max_event_year = max(years)
    # If article published in 2025/2026 only cites an event from >= 2 years earlier and doesn't discuss a multi-year comparison
    if pub_dt.year - max_event_year >= 2 and not any(w in (text or "").lower() for w in ("compared to", "since ", "anniversary", "retrospective", "historical")):
        return (
            f"Article publication year ({pub_dt.year}) lags the referenced event year ({max_event_year}) by "
            f"{pub_dt.year - max_event_year} years; verify whether figures or events are outdated."
        )
    return None


def _article_row_to_norm(row: Dict[str, Any]) -> Dict[str, Any]:
    title = row.get("title") or ""
    summary = row.get("summary") or ""
    full_text = f"{title}. {summary}".strip()
    pub = row.get("publisher") or "Unknown"
    url = row.get("source_url")
    return {
        "id": row["id"],
        "title": title,
        "summary": summary,
        "raw_text": full_text,
        "publisher": pub,
        "parent_org": _normalize_parent_org(pub),
        "source_url": url,
        "canonical_url": canonical_url(url),
        "language": row.get("language") or "en",
        "category": row.get("category") or "General",
        "source_category": row.get("source_category") or "wire_and_journalism",
        "published_at": row.get("published_at"),
        "retrieved_at": row.get("retrieved_at"),
        "agency_attribution": detect_agency(full_text, pub),
        "citations": extract_citations_and_docs(full_text),
        "quotes": extract_quotes(full_text),
        "entities": claim_service.extract_entities(full_text),
    }


def _cluster_independent_paths(
    evidence_items: List[Dict[str, Any]],
    cand_map: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Group matched candidate articles into independent reporting paths using:
      1. Parent-organization identity (e.g., The Hindu National & The Hindu Business = 1 org)
      2. Information DNA pairwise dependency among candidates (shared agency, syndication,
         direct citation, shared primary document, high shingle similarity).
    Never invents independence when candidates share a wire/syndicated lineage.
    """
    indep_items = [e for e in evidence_items if e.get("is_independent_source")]
    if not indep_items:
        return []

    parent = {i: i for i in range(len(indep_items))}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    pair_reasons: Dict[Tuple[int, int], str] = {}
    for i in range(len(indep_items)):
        for j in range(i + 1, len(indep_items)):
            ai = cand_map.get(indep_items[i]["article_id"])
            aj = cand_map.get(indep_items[j]["article_id"])
            if not ai or not aj:
                continue
            if ai["parent_org"] == aj["parent_org"]:
                union(i, j)
                pair_reasons[(i, j)] = f"same_parent_organization:{ai['parent_org']}"
                continue
            dep_rec, _, _ = information_dna_service.classify_pair_dependency(ai, aj)
            dep_type = dep_rec["relationship_type"]
            if dep_type in (
                "explicit_news_agency_attribution",
                "likely_syndication",
                "directly_cited_source",
                "shared_primary_document",
                "strong_textual_similarity",
            ):
                union(i, j)
                pair_reasons[(i, j)] = f"dna_{dep_type}"

    groups: Dict[int, List[int]] = {}
    for idx in range(len(indep_items)):
        groups.setdefault(find(idx), []).append(idx)

    paths: List[Dict[str, Any]] = []
    for p_idx, members in enumerate(groups.values(), start=1):
        art_ids = [indep_items[m]["article_id"] for m in members]
        pubs = sorted({indep_items[m]["publisher"] for m in members})
        reasons = [
            pair_reasons[(min(a, b), max(a, b))]
            for a in members
            for b in members
            if a < b and (a, b) in pair_reasons
        ]
        paths.append(
            {
                "path_id": f"PATH-{p_idx}",
                "article_ids": art_ids,
                "publishers": pubs,
                "articles_in_path": len(members),
                "grouping_basis": sorted(set(reasons)) or ["distinct_independent_publisher"],
            }
        )
    return paths


class DatabaseOnlyVerificationService:
    """Strict local-database-only claim verification service (zero external lookups)."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db

    def _build_structured_claim(self, clm: Dict[str, Any], target_art: Dict[str, Any]) -> Dict[str, Any]:
        sent = clm["original_text"]
        low = sent.lower()
        ents = clm["entities"]
        qty = parse_quantity(sent)
        period = extract_reporting_period(sent)
        cits = extract_citations_and_docs(sent)
        quotes = extract_quotes(sent)
        unc_markers = [m for m in CONDITIONAL_UNCERTAINTY_CUES if m in low]
        return {
            "claim_index": clm["claim_index"],
            "original_sentence": sent,
            "source_article_id": target_art["id"],
            "language": clm["language"],
            "statement_type": clm["statement_type"],
            "is_checkable": clm["is_checkable"],
            "subject": clm.get("subject"),
            "predicate": clm.get("predicate_action"),
            "object": _extract_object_clause(sent, clm.get("predicate_action")),
            "named_entities": {
                "people": ents.get("people", []),
                "organizations": ents.get("organizations", []),
                "locations": ents.get("locations", []),
                "events": ents.get("events", []),
            },
            "dates": ents.get("dates", []),
            "reporting_period": period,
            "quantities": [qty] if qty else [],
            "locations": ents.get("locations", []),
            "attributions": cits.get("attributed_sources", []),
            "quoted_statements": quotes,
            "uncertainty_or_conditional_markers": unc_markers[:5],
            "universal_quantifiers": ents.get("universal_quantifiers", []),
        }

    def _compare_claim_against_candidate(
        self,
        claim_text: str,
        claim_entities: Dict[str, Any],
        structured_claim: Dict[str, Any],
        target_art: Dict[str, Any],
        cand_art: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Evaluate whether a stored eligible DB article supports, contradicts, or adds context to a claim."""
        c_toks = substantive_tokens(claim_text)
        d_toks = substantive_tokens(cand_art["raw_text"])
        shared_toks = c_toks & d_toks
        tok_recall = len(shared_toks) / max(1, len(c_toks))

        c_ents = {
            e.lower()
            for k in ("organizations", "locations", "events", "people")
            for e in (claim_entities.get(k) or [])
            if e.lower() not in (GENERIC_LOCATIONS | GENERIC_ORGS)
        }
        # Cross-lingual canonical entity expansion on the claim itself
        _, c_cl_map = multilingual_service.expand_cross_lingual_terms(claim_text)
        for _, targets in c_cl_map.items():
            for t in targets:
                if t in (
                    "karnataka", "bengaluru", "cauvery", "wayanad", "neet", "chandrayaan",
                    "isro", "ayodhya", "tamil nadu", "supreme court", "gst", "budget",
                    "drought", "landslide", "water crisis", "loan waiver", "guarantee",
                    "metro", "rbi", "flood", "earthquake",
                ):
                    c_ents.add(t)

        d_ents = article_canonical_entities(cand_art)
        shared_ents = c_ents & d_ents

        # 1. Strict People / Organization collision guard (rejects swapped actors sharing surface keywords)
        c_people = {p.lower() for p in (claim_entities.get("people") or [])}
        d_people = {p.lower() for p in (cand_art["entities"].get("people") or [])}
        c_orgs = {o.lower() for o in (claim_entities.get("organizations") or []) if o.lower() not in GENERIC_ORGS}
        d_orgs = {o.lower() for o in (cand_art["entities"].get("organizations") or []) if o.lower() not in GENERIC_ORGS}
        c_events = {e.lower() for e in (claim_entities.get("events") or [])}
        d_events = {e.lower() for e in (cand_art["entities"].get("events") or [])}

        # Reject mismatched organizations (e.g., ISRO vs NASA, RBI vs SEBI)
        if c_orgs and d_orgs and not (c_orgs & d_orgs):
            return None
        # Reject mismatched people when no shared named event or shared org bridges them
        if c_people and d_people and not (c_people & d_people) and not (c_orgs & d_orgs) and not (c_events & d_events):
            return None

        # 2. Location guard: reject disjoint cities UNLESS same named org/event bridges cross-city reporting
        #    (handles Adversarial Case #5: same national/regional event reported from New Delhi & Bengaluru!)
        c_locs = {l.lower() for l in (claim_entities.get("locations") or []) if l.lower() not in GENERIC_LOCATIONS}
        d_locs = {l.lower() for l in (cand_art["entities"].get("locations") or []) if l.lower() not in GENERIC_LOCATIONS}
        same_named_event_or_org = bool((c_orgs & d_orgs) or (c_events & d_events))
        if c_locs and d_locs and not (c_locs & d_locs):
            # Only permit cross-location match if they share a concrete organization/event AND substantive non-location tokens
            if not same_named_event_or_org:
                return None

        # 3. Substantive non-location & non-generic-title topic alignment
        #    (prevents unrelated stories in the same city OR sharing generic titles like 'chief minister' colliding!)
        non_loc_shared = shared_toks - c_locs - d_locs - CITY_TOKENS - GENERIC_OFFICE_TOKENS
        is_cross_lingual = (
            target_art["language"] != cand_art["language"]
            or "mixed" in (target_art["language"], cand_art["language"])
        )
        if not (
            (len(shared_ents) >= 1 and len(non_loc_shared) >= 2)
            or (len(non_loc_shared) >= 3 and tok_recall >= 0.28)
            or (is_cross_lingual and len(shared_ents) >= 1 and len(non_loc_shared) >= 1)
        ):
            return None

        # 4. Different-event date separation guard (Adversarial Case #4: similar wording, different specific date!)
        c_full_dates = set(re.findall(r"\b(?:20\d{2}-\d{2}-\d{2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+20\d{2})\b", claim_text, re.IGNORECASE))
        d_full_dates = set(re.findall(r"\b(?:20\d{2}-\d{2}-\d{2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+20\d{2})\b", cand_art["raw_text"], re.IGNORECASE))
        c_fd_norm = {x.lower().replace(",", "") for x in c_full_dates}
        d_fd_norm = {x.lower().replace(",", "") for x in d_full_dates}
        if c_fd_norm and d_fd_norm and not (c_fd_norm & d_fd_norm):
            # If they have completely different exact dates AND do NOT reference an update/revision of the earlier date,
            # treat as distinct events unless an outdated/recycled cue explicitly links them
            d_low_pre = cand_art["raw_text"].lower()
            if not any(u in d_low_pre for u in (UPDATE_REVISION_CUES + OUTDATED_CUES)):
                return None

        # 5. Information DNA provenance dependency detection (prevents syndicated/repeated-claim inflation!)
        # For unattributed user text/media queries (no source URL), a stored published article matching the user's
        # claim wording is NOT a "syndicated reprint of the user"; candidate-vs-candidate syndication is still
        # strictly collapsed by `_cluster_independent_paths(...)`.
        is_unattributed_user_query = (
            target_art.get("source_category") == "user_submission" and not target_art.get("canonical_url")
        )
        if is_unattributed_user_query:
            dep_type = "independent_published_report"
            dep_rec = {"explanation": "Stored published news report evaluated against user-submitted claim (candidate-to-candidate syndication is still collapsed)."}
            is_syndicated_or_dep = False
            dep_reason = None
        else:
            dep_rec, _, _ = information_dna_service.classify_pair_dependency(target_art, cand_art)
            dep_type = dep_rec["relationship_type"]
            shingle_sim = jaccard(shingles(target_art["raw_text"], 4), shingles(cand_art["raw_text"], 4))
            same_parent_org = target_art["parent_org"] == cand_art["parent_org"]
            is_syndicated_or_dep = (
                same_parent_org
                or dep_type in (
                    "explicit_news_agency_attribution",
                    "likely_syndication",
                    "directly_cited_source",
                    "shared_primary_document",
                    "strong_textual_similarity",
                )
                or shingle_sim >= 0.35
            )
            dep_reason = None
            if same_parent_org:
                dep_reason = f"Same parent publishing organization ({cand_art['parent_org']}); not counted as independent corroboration."
            elif is_syndicated_or_dep:
                dep_reason = f"Detected Information DNA dependency '{dep_type}' (shingle similarity {shingle_sim:.2f}); not counted as independent corroboration."

        # 6. Nuanced 6-Class Discrepancy & Stance Evaluation (Section 4.3)
        c_qtys = _extract_all_quantities(claim_text)
        d_qtys = _extract_all_quantities(cand_art["raw_text"])
        matched_qty_pair: Optional[Tuple[Dict[str, Any], Dict[str, Any]]] = None
        for cq in c_qtys:
            for dq in d_qtys:
                if cq["dimension"] == dq["dimension"] and cq["dimension"] != "raw_number":
                    matched_qty_pair = (cq, dq)
                    break
            if matched_qty_pair:
                break
        if matched_qty_pair is None and c_qtys and d_qtys:
            if c_qtys[0]["dimension"] == d_qtys[0]["dimension"]:
                matched_qty_pair = (c_qtys[0], d_qtys[0])

        c_period = structured_claim.get("reporting_period")
        d_period = extract_reporting_period(cand_art["raw_text"])
        c_neg = bool(claim_entities.get("negation_cues"))
        d_neg = bool((cand_art["entities"] or {}).get("negation_cues"))
        c_low = claim_text.lower()
        d_low = cand_art["raw_text"].lower()
        d_has_refutation = any(cue in d_low for cue in REFUTATION_CUES)
        d_has_outdated = any(cue in d_low for cue in OUTDATED_CUES)
        d_has_update = any(cue in d_low for cue in UPDATE_REVISION_CUES)
        t_dt = parse_iso_dt(target_art.get("published_at"))
        d_dt = parse_iso_dt(cand_art.get("published_at"))
        cand_is_later = bool(t_dt and d_dt and (d_dt - t_dt).total_seconds() >= 6 * 3600)

        # Measurement method comparison (e.g., estimated/provisional vs confirmed/audited)
        c_is_est = any(m in c_low for m in MEASUREMENT_ESTIMATE_CUES)
        d_is_est = any(m in d_low for m in MEASUREMENT_ESTIMATE_CUES)
        c_is_conf = any(m in c_low for m in MEASUREMENT_CONFIRMED_CUES)
        d_is_conf = any(m in d_low for m in MEASUREMENT_CONFIRMED_CUES)
        different_measurement = (c_is_est and d_is_conf) or (c_is_conf and d_is_est)

        # Scope / incomplete-context comparison (universal claim vs qualified/conditional evidence)
        c_universal = bool(claim_entities.get("universal_quantifiers"))
        d_qualified = any(q in d_low for q in SCOPE_QUALIFIER_CUES)

        # Conflicting quotations check (Adversarial Case #9: two quoted spokespersons disagree)
        t_quotes = target_art.get("quotes") or []
        d_quotes = cand_art.get("quotes") or []
        t_attrs = set(a.lower() for a in (target_art.get("citations", {}).get("attributed_sources") or []))
        d_attrs = set(a.lower() for a in (cand_art.get("citations", {}).get("attributed_sources") or []))
        both_quoted_diff_speakers = bool((t_quotes and d_quotes) and (t_attrs and d_attrs and not (t_attrs & d_attrs)))

        stance = "context"
        evidence_relationship = "contextual_coverage"
        discrepancy_class = "contextual"
        rationale = ""

        if d_has_outdated:
            stance = "outdated_or_context"
            evidence_relationship = "outdated_or_recycled"
            discrepancy_class = "incomplete_context_apparent_contradiction"
            rationale = f"{cand_art['publisher']} flags this claim or media as outdated/recycled from an earlier timeframe."
        elif matched_qty_pair is not None:
            c_qty, d_qty = matched_qty_pair
            diff_period = bool(c_period and d_period and c_period.lower() != d_period.lower())
            rel_diff = abs(c_qty["normalized_value"] - d_qty["normalized_value"]) / max(
                1.0, max(abs(c_qty["normalized_value"]), abs(d_qty["normalized_value"]))
            )
            if diff_period and rel_diff > 0.01:
                stance = "outdated_or_context"
                evidence_relationship = "different_reporting_period"
                discrepancy_class = "different_reporting_period"
                rationale = (
                    f"{cand_art['publisher']} cites {d_qty['raw_match']} for a different reporting period "
                    f"({d_period} vs {c_period}); not a direct contradiction."
                )
            elif rel_diff > 0.05 and (d_has_update and (cand_is_later or not t_dt)):
                stance = "outdated_or_context"
                evidence_relationship = "updated_report"
                discrepancy_class = "updated_report"
                rationale = (
                    f"{cand_art['publisher']} publishes a later revised/updated figure ({d_qty['raw_match']}) "
                    f"superseding the earlier figure ({c_qty['raw_match']})."
                )
            elif rel_diff > 0.05 and different_measurement:
                stance = "outdated_or_context"
                evidence_relationship = "different_measurement_method"
                discrepancy_class = "different_measurement_method"
                rationale = (
                    f"{cand_art['publisher']} reports {d_qty['raw_match']} under a different measurement basis "
                    f"(provisional/estimated vs confirmed/audited) compared to {c_qty['raw_match']}."
                )
            elif 0.005 < rel_diff <= 0.05:
                stance = "supports"
                evidence_relationship = "minor_numerical_discrepancy"
                discrepancy_class = "minor_numerical_discrepancy"
                rationale = (
                    f"{cand_art['publisher']} reports a closely aligned figure ({d_qty['raw_match']} vs {c_qty['raw_match']}, "
                    f"~{rel_diff * 100:.1f}% minor variance) on the same event."
                )
            elif rel_diff <= 0.005:
                if c_neg != d_neg and (d_has_refutation or c_neg):
                    stance = "contradicts"
                    evidence_relationship = "contradicts_claim"
                    discrepancy_class = "genuine_contradiction"
                    rationale = f"{cand_art['publisher']} reports opposite polarity on aligned figure ({d_qty['raw_match']})."
                elif c_universal and d_qualified and not any(q in c_low for q in SCOPE_QUALIFIER_CUES):
                    stance = "outdated_or_context"
                    evidence_relationship = "incomplete_context_apparent_contradiction"
                    discrepancy_class = "incomplete_context_apparent_contradiction"
                    rationale = (
                        f"{cand_art['publisher']} cites the same figure ({d_qty['raw_match']}) with essential "
                        "eligibility/scope qualifiers omitted from the claim."
                    )
                else:
                    stance = "supports"
                    evidence_relationship = "supports_claim"
                    discrepancy_class = "aligned"
                    rationale = f"{cand_art['publisher']} corroborates figure ({d_qty['raw_match']}) with aligned entities ({sorted(shared_ents)[:3]})."
            else:
                if both_quoted_diff_speakers:
                    stance = "context"
                    evidence_relationship = "conflicting_quotations"
                    discrepancy_class = "incomplete_context_apparent_contradiction"
                    rationale = (
                        f"{cand_art['publisher']} quotes a different attributed source citing {d_qty['raw_match']} "
                        f"vs {c_qty['raw_match']} (conflicting attributed statements)."
                    )
                else:
                    stance = "contradicts"
                    evidence_relationship = "contradicts_claim"
                    discrepancy_class = "genuine_contradiction"
                    rationale = (
                        f"{cand_art['publisher']} reports a materially conflicting figure ({d_qty['raw_match']} vs "
                        f"claim's {c_qty['raw_match']}) for the same event and period."
                    )
        elif c_universal and d_qualified and not any(q in c_low for q in SCOPE_QUALIFIER_CUES):
            stance = "outdated_or_context"
            evidence_relationship = "incomplete_context_apparent_contradiction"
            discrepancy_class = "incomplete_context_apparent_contradiction"
            rationale = (
                f"{cand_art['publisher']} adds mandatory scope/eligibility qualifiers absent from the universal claim."
            )
        elif cand_art["source_category"] == "independent_fact_check" and d_has_refutation:
            # Real-world live RSS safeguard (caught during v2.6 UAT):
            # A fact-check debunking unrelated viral video/visuals about an event does NOT contradict
            # a factual news report about the underlying event itself — classify as contextual warning!
            cand_debunks_visuals = any(vc in d_low for vc in VISUAL_MISATTRIBUTION_DEBUNK_CUES)
            target_discusses_visuals = any(w in c_low for w in ("video", "visuals", "clip", "footage", "photo", "viral"))
            if cand_debunks_visuals and not target_discusses_visuals:
                stance = "context"
                evidence_relationship = "contextual_coverage"
                discrepancy_class = "incomplete_context_apparent_contradiction"
                rationale = (
                    f"Stored fact-check ({cand_art['publisher']}) debunks misattributed/unrelated viral visuals "
                    "circulating around this topic rather than contradicting the underlying news event."
                )
            else:
                stance = "supports" if c_neg else "contradicts"
                evidence_relationship = "supports_claim" if stance == "supports" else "contradicts_claim"
                discrepancy_class = "aligned" if stance == "supports" else "genuine_contradiction"
                rationale = (
                    f"Stored fact-check article ({cand_art['publisher']}) explicitly refutes this assertion."
                    if stance == "contradicts"
                    else f"Stored fact-check ({cand_art['publisher']}) aligns with the claim's denial."
                )
        elif both_quoted_diff_speakers and (c_neg != d_neg or d_has_refutation):
            stance = "contradicts"
            evidence_relationship = "conflicting_quotations"
            discrepancy_class = "incomplete_context_apparent_contradiction"
            rationale = (
                f"{cand_art['publisher']} quotes an opposing official/spokesperson statement regarding "
                f"{sorted(shared_ents)[:3] or sorted(non_loc_shared)[:3]}."
            )
        elif d_has_refutation and not c_neg:
            stance = "contradicts"
            evidence_relationship = "contradicts_claim"
            discrepancy_class = "genuine_contradiction"
            rationale = f"{cand_art['publisher']} explicitly denies or refutes aspects of this claim."
        elif c_neg != d_neg and (len(shared_ents) >= 1 and len(non_loc_shared) >= 2):
            stance = "contradicts"
            evidence_relationship = "contradicts_claim"
            discrepancy_class = "genuine_contradiction"
            rationale = f"{cand_art['publisher']} reports opposite polarity on the same entities ({sorted(shared_ents)[:3]})."
        elif c_qtys and d_qtys and c_qtys[0]["dimension"] != d_qtys[0]["dimension"] and len(non_loc_shared) < 3:
            # Guard against Adversarial Case #7: unrelated numeric units/dimensions (e.g. 50 km vs 50 crore)
            return None
        elif len(non_loc_shared) >= 3 or (len(shared_ents) >= 1 and tok_recall >= 0.28) or (is_cross_lingual and len(shared_ents) >= 1 and len(non_loc_shared) >= 1):
            stance = "supports"
            evidence_relationship = "supports_claim"
            discrepancy_class = "aligned"
            rationale = f"{cand_art['publisher']} reports aligned facts on {sorted(shared_ents)[:3] or sorted(non_loc_shared)[:3]}."
        else:
            stance = "context"
            evidence_relationship = "contextual_coverage"
            discrepancy_class = "contextual"
            rationale = f"{cand_art['publisher']} provides related contextual coverage without directly confirming or refuting."

        excerpt = _extract_best_excerpt(cand_art["raw_text"], claim_text)
        return {
            "article_id": cand_art["id"],
            "publisher": cand_art["publisher"],
            "parent_org": cand_art["parent_org"],
            "title": cand_art["title"],
            "source_url": cand_art["source_url"],
            "published_at": cand_art["published_at"],
            "retrieved_at": cand_art["retrieved_at"],
            "language": cand_art["language"],
            "source_category": cand_art["source_category"],
            "relevant_excerpt": excerpt,
            "matched_claim": claim_text,
            "stance": stance,
            "evidence_relationship": evidence_relationship,
            "discrepancy_classification": discrepancy_class,
            "rationale": rationale,
            "shared_entities": sorted(shared_ents)[:6],
            "shared_tokens": sorted(shared_toks)[:8],
            "token_recall": round(tok_recall, 4),
            "dna_dependency_type": dep_type,
            "source_independence_classification": dep_type,
            "dna_dependency_explanation": dep_rec["explanation"],
            "is_independent_source": not is_syndicated_or_dep,
            "excluded_from_independent_count_reason": dep_reason,
        }

    def verify_article_from_database(
        self,
        article_id: str,
        max_candidates: int = 250,
    ) -> Optional[Dict[str, Any]]:
        """
        Verify a stored article in `live_news_items` strictly against OTHER eligible articles
        already stored in `live_news_items`. Zero external API or web calls.
        """
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM live_news_items WHERE id = ?", (article_id,)).fetchone()
            if not row:
                return None
            target = _article_row_to_norm(dict(row))
            other_rows = conn.execute(
                """
                SELECT * FROM live_news_items
                WHERE id != ?
                ORDER BY COALESCE(published_at, retrieved_at) DESC
                LIMIT ?
                """,
                (article_id, max_candidates),
            ).fetchall()

        return self._verify_target_against_rows(target, [dict(r) for r in other_rows])

    def verify_claims_against_database(
        self,
        title: str,
        content_text: str,
        source_url: Optional[str] = None,
        language: str = "auto",
        publisher: str = "User Submission",
        published_at: Optional[str] = None,
        exclude_article_id: Optional[str] = None,
        max_candidates: int = 300,
    ) -> Dict[str, Any]:
        """
        TruthLens 2.8 Unified Strict Database-Only Claim Verification for arbitrary multimodal
        content (plain text, OCR text, video transcript+OCR, or extracted URL article text).
        Compares EXCLUSIVELY against eligible stored rows in `live_news_items`:
          - Zero external web search or Wikipedia fallback
          - Excludes exact canonical URL match and near-verbatim self-copies
          - Never uses Community Signals as published-news evidence
          - Counts only independent reporting paths (Union-Find Information DNA clustering)
        """
        clean_title = (title or "").strip()[:280]
        clean_body = (content_text or "").strip()
        if not clean_title:
            clean_title = clean_body[:140]
        det_lang = language
        if not det_lang or det_lang == "auto":
            det_lang = multilingual_service.detect_language(f"{clean_title} {clean_body}")["code"]

        synthetic_row = {
            "id": exclude_article_id or f"SUB-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
            "title": clean_title,
            "summary": clean_body if clean_body != clean_title else "",
            "publisher": publisher or "User Submission",
            "source_url": source_url,
            "published_at": published_at,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "language": det_lang,
            "source_category": "user_submission",
        }
        target = _article_row_to_norm(synthetic_row)

        with self.db.connection() as conn:
            if exclude_article_id:
                other_rows = conn.execute(
                    """
                    SELECT * FROM live_news_items
                    WHERE id != ?
                    ORDER BY COALESCE(published_at, retrieved_at) DESC
                    LIMIT ?
                    """,
                    (exclude_article_id, max_candidates),
                ).fetchall()
            else:
                other_rows = conn.execute(
                    """
                    SELECT * FROM live_news_items
                    ORDER BY COALESCE(published_at, retrieved_at) DESC
                    LIMIT ?
                    """,
                    (max_candidates,),
                ).fetchall()

        return self._verify_target_against_rows(target, [dict(r) for r in other_rows], is_user_claim_query=True)

    def _verify_target_against_rows(
        self,
        target: Dict[str, Any],
        other_rows: List[Dict[str, Any]],
        is_user_claim_query: bool = False,
    ) -> Dict[str, Any]:
        article_id = target["id"]

        # Filter out exact canonical URL duplicates & near-verbatim article copies BEFORE comparison
        eligible_candidates: List[Dict[str, Any]] = []
        excluded_duplicates: List[Dict[str, Any]] = []
        target_shingles = shingles(target["raw_text"], 4)
        cand_map: Dict[str, Dict[str, Any]] = {}
        for r in other_rows:
            cand = _article_row_to_norm(r)
            if cand["id"] == target["id"]:
                continue
            if target["canonical_url"] and cand["canonical_url"] and target["canonical_url"] == cand["canonical_url"]:
                excluded_duplicates.append({"article_id": cand["id"], "publisher": cand["publisher"], "reason": "exact_canonical_url_duplicate"})
                continue
            # For article-to-article checks (or URL submissions), exclude near-verbatim reprints/self-copies.
            # For short user text queries without a URL, a user may paste a headline/sentence to check if stored news confirms it.
            if (not is_user_claim_query or bool(target["canonical_url"])) and len(target_shingles) >= 5 and jaccard(target_shingles, shingles(cand["raw_text"], 4)) >= 0.85:
                excluded_duplicates.append({"article_id": cand["id"], "publisher": cand["publisher"], "reason": "near_verbatim_duplicate_copy"})
                continue
            eligible_candidates.append(cand)
            cand_map[cand["id"]] = cand

        # Check internal article integrity signals (headline-vs-body mismatch & pub-vs-event date gap)
        headline_mismatch = _detect_headline_body_mismatch(target["title"], target["summary"])
        pub_event_gap = _detect_pub_vs_event_date_gap(target.get("published_at"), target["raw_text"])

        extraction = claim_service.extract_claims(target["raw_text"], source_url=target.get("source_url"))
        claims_out: List[Dict[str, Any]] = []
        all_supporting: List[Dict[str, Any]] = []
        all_contradicting: List[Dict[str, Any]] = []
        all_context: List[Dict[str, Any]] = []
        compared_article_ids: Set[str] = set()
        discrepancy_counts: Dict[str, int] = {}

        for clm in extraction["claims"]:
            structured = self._build_structured_claim(clm, target)
            if not clm["is_checkable"]:
                claims_out.append(
                    {
                        **structured,
                        "text": clm["text"],
                        "verdict": DB_VERDICT_OPINION,
                        "reasoning": clm["classification_rationale"],
                        "independent_supporting_paths": 0,
                        "independent_contradicting_paths": 0,
                        "supporting_reports": [],
                        "contradicting_reports": [],
                        "context_reports": [],
                    }
                )
                continue

            matches: List[Dict[str, Any]] = []
            for cand in eligible_candidates:
                m = self._compare_claim_against_candidate(clm["text"], clm["entities"], structured, target, cand)
                if m:
                    matches.append(m)
                    compared_article_ids.add(m["article_id"])
                    dc = m["discrepancy_classification"]
                    discrepancy_counts[dc] = discrepancy_counts.get(dc, 0) + 1

            supp = [m for m in matches if m["stance"] == "supports"]
            contra = [m for m in matches if m["stance"] == "contradicts"]
            ctx = [m for m in matches if m["stance"] in ("context", "outdated_or_context")]

            supp_paths = _cluster_independent_paths(supp, cand_map)
            contra_paths = _cluster_independent_paths(contra, cand_map)
            indep_supp_cnt = len(supp_paths)
            indep_contra_cnt = len(contra_paths)
            has_outdated_ctx = any(m["stance"] == "outdated_or_context" for m in ctx)
            has_quote_conflict = any(m["evidence_relationship"] == "conflicting_quotations" for m in (contra + ctx))

            if indep_supp_cnt > 0 and indep_contra_cnt > 0:
                c_verdict = DB_VERDICT_MIXED
                c_reason = (
                    f"Database reports conflict: {indep_supp_cnt} independent reporting path(s) support while "
                    f"{indep_contra_cnt} independent reporting path(s) contradict this claim."
                )
            elif has_quote_conflict and indep_contra_cnt > 0 and indep_supp_cnt == 0:
                c_verdict = DB_VERDICT_MIXED
                c_reason = (
                    "Stored database reports contain conflicting attributed quotations from different speakers/officials; "
                    "not classified as an outright falsehood."
                )
            elif indep_contra_cnt > 0:
                c_verdict = DB_VERDICT_CONTRADICTED
                c_reason = f"Contradicted by {indep_contra_cnt} independent stored database reporting path(s)."
            elif has_outdated_ctx and indep_supp_cnt == 0:
                c_verdict = DB_VERDICT_OUTDATED_CONTEXT
                ctx_types = sorted({m["discrepancy_classification"] for m in ctx if m["stance"] == "outdated_or_context"})
                c_reason = f"Stored database reports indicate {', '.join(ctx_types).replace('_', ' ')} rather than direct contradiction."
            elif indep_supp_cnt > 0:
                if headline_mismatch:
                    c_verdict = DB_VERDICT_OUTDATED_CONTEXT
                    c_reason = f"Headline-body discrepancy detected: {headline_mismatch['rationale']}"
                else:
                    c_verdict = DB_VERDICT_SUPPORTED
                    c_reason = f"Supported by {indep_supp_cnt} independent stored database reporting path(s)."
            elif supp and indep_supp_cnt == 0:
                c_verdict = DB_VERDICT_INSUFFICIENT
                c_reason = (
                    f"{DB_INSUFFICIENT_MESSAGE} Matching stored articles are syndicated, shared-wire, or same-organization "
                    "copies (0 independent reporting paths)."
                )
            else:
                c_verdict = DB_VERDICT_INSUFFICIENT
                c_reason = DB_INSUFFICIENT_MESSAGE

            all_supporting.extend(supp)
            all_contradicting.extend(contra)
            all_context.extend(ctx)
            claims_out.append(
                {
                    **structured,
                    "text": clm["text"],
                    "verdict": c_verdict,
                    "reasoning": c_reason,
                    "independent_supporting_count": indep_supp_cnt,
                    "independent_contradicting_count": indep_contra_cnt,
                    "independent_supporting_paths": indep_supp_cnt,
                    "independent_contradicting_paths": indep_contra_cnt,
                    "supporting_reports": supp,
                    "contradicting_reports": contra,
                    "context_reports": ctx,
                }
            )

        # Aggregate article-level DB-only verdict
        factual = [c for c in claims_out if c["verdict"] != DB_VERDICT_OPINION]
        if not factual:
            overall = DB_VERDICT_OPINION
            explanation = "Extracted sentences are opinions, predictions, questions, or non-verifiable remarks rather than factual claims."
        else:
            f_verdicts = [c["verdict"] for c in factual]
            if (DB_VERDICT_SUPPORTED in f_verdicts and DB_VERDICT_CONTRADICTED in f_verdicts) or DB_VERDICT_MIXED in f_verdicts:
                overall = DB_VERDICT_MIXED
                explanation = "Stored database reports contain both supporting and contradicting evidence or conflicting attributed statements."
            elif DB_VERDICT_CONTRADICTED in f_verdicts:
                overall = DB_VERDICT_CONTRADICTED
                explanation = "One or more factual claims are contradicted by independent eligible articles stored in the TruthLens database."
            elif DB_VERDICT_OUTDATED_CONTEXT in f_verdicts:
                overall = DB_VERDICT_OUTDATED_CONTEXT
                explanation = "Stored database reports indicate updated figures, differing reporting periods, measurement differences, or missing context."
            elif headline_mismatch is not None:
                overall = DB_VERDICT_OUTDATED_CONTEXT
                explanation = f"Headline vs article body discrepancy detected: {headline_mismatch['rationale']}"
                discrepancy_counts["incomplete_context_apparent_contradiction"] = discrepancy_counts.get("incomplete_context_apparent_contradiction", 0) + 1
            elif DB_VERDICT_SUPPORTED in f_verdicts:
                if pub_event_gap:
                    overall = DB_VERDICT_OUTDATED_CONTEXT
                    explanation = pub_event_gap
                else:
                    overall = DB_VERDICT_SUPPORTED
                    explanation = "Factual claims align with independent eligible articles stored in the TruthLens database."
            elif pub_event_gap and compared_article_ids:
                overall = DB_VERDICT_OUTDATED_CONTEXT
                explanation = pub_event_gap
            elif pub_event_gap and not compared_article_ids:
                # Even without matching DB articles, explicit publication-vs-event multi-year lag is flagged honestly
                overall = DB_VERDICT_OUTDATED_CONTEXT
                explanation = pub_event_gap
            else:
                overall = DB_VERDICT_INSUFFICIENT
                explanation = DB_INSUFFICIENT_MESSAGE

        def _dedup_ev(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            seen: Set[str] = set()
            out: List[Dict[str, Any]] = []
            for it in items:
                if it["article_id"] not in seen:
                    seen.add(it["article_id"])
                    out.append(it)
            return out

        supp_u = _dedup_ev(all_supporting)
        contra_u = _dedup_ev(all_contradicting)
        ctx_u = _dedup_ev(all_context)
        all_paths = _cluster_independent_paths(supp_u + contra_u, cand_map)
        indep_paths_count = len(all_paths)
        syndicated_excluded = sum(1 for m in (supp_u + contra_u) if not m["is_independent_source"])

        missing_evidence: List[str] = []
        if overall == DB_VERDICT_INSUFFICIENT:
            missing_evidence.append(DB_INSUFFICIENT_MESSAGE)
            if syndicated_excluded > 0:
                missing_evidence.append(
                    f"{syndicated_excluded} matching database article(s) were excluded from independent corroboration due to syndication, shared wire attribution, or same parent publisher."
                )
        elif indep_paths_count == 1:
            missing_evidence.append("Only one independent stored reporting path matched; monitor additional independent feeds before drawing firm conclusions.")
        if headline_mismatch:
            missing_evidence.append(f"Headline context warning: {headline_mismatch['rationale']}")
        if pub_event_gap:
            missing_evidence.append(pub_event_gap)

        now_iso = datetime.now(timezone.utc).isoformat()
        return {
            "article_id": article_id,
            "article_title": target["title"],
            "article_publisher": target["publisher"],
            "article_language": target["language"],
            "article_published_at": target["published_at"],
            "article_source_url": target["source_url"],
            "verification_mode": "STRICT_DATABASE_ONLY",
            "external_search_invoked": False,
            "community_reports_used_as_news_evidence": False,
            "self_article_excluded": True,
            "overall_verdict": overall,
            "explanation": explanation,
            "database_coverage_disclaimer": DB_COVERAGE_DISCLAIMER,
            "eligible_database_articles_scanned": len(eligible_candidates),
            "compared_database_articles_count": len(compared_article_ids),
            "independent_corroborating_or_refuting_sources": indep_paths_count,
            "independent_reporting_paths_count": indep_paths_count,
            "independent_reporting_paths": all_paths,
            "syndicated_or_dependent_matches_not_double_counted": syndicated_excluded,
            "excluded_duplicate_articles": excluded_duplicates,
            "discrepancy_summary": discrepancy_counts,
            "headline_body_check": headline_mismatch,
            "publication_vs_event_date_warning": pub_event_gap,
            "claims": claims_out,
            "supporting_database_reports": supp_u,
            "contradicting_database_reports": contra_u,
            "context_database_reports": ctx_u,
            "missing_evidence": missing_evidence,
            "limitations": [
                DB_COVERAGE_DISCLAIMER,
                "Source independence is inferred from stored text, parent-publisher identity, agency markers, and citations; uncredited syndication outside stored text cannot always be ruled out.",
            ],
            "verified_at": now_iso,
        }


db_only_verification_service = DatabaseOnlyVerificationService()
