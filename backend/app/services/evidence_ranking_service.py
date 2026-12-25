"""
TruthLens 2.0 Evidence Reranking & Relevance Threshold Service (Part 6.2)
-------------------------------------------------------------------------
Reranks retrieved candidate passages using:
  - Lexical BM25 + TF-IDF / Dense semantic score
  - Entity overlap (organizations, locations, events, people)
  - Numerical / quantitative token overlap
  - Temporal alignment
  - Source category weighting
Enforces a strict relevance threshold so unrelated records are NEVER returned as matches.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from .claim_service import claim_service
from .multilingual_service import multilingual_service
from .source_validation_service import source_validation_service

# Minimum combined relevance score required before a passage is considered relevant to a claim.
MIN_RELEVANCE_THRESHOLD = 0.25
MIN_TOKEN_OR_ENTITY_FLOOR = 0.16

_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being", "to", "of",
    "in", "on", "at", "for", "with", "by", "from", "as", "that", "this", "it", "its",
    "and", "or", "but", "has", "have", "had", "not", "no", "will", "would", "can",
    "could", "should", "may", "might", "their", "they", "them", "he", "she", "we",
    "you", "about", "into", "over", "after", "under", "more", "most", "very", "also",
    "said", "says", "claim", "claims", "news", "report", "reports",
    "private", "company", "launched", "last", "new", "day", "today", "yesterday",
    "ಮತ್ತು", "ಅಥವಾ", "ಈ", "ಆ", "ಒಂದು", "ಇದು", "ಅದು", "ಎಂದು", "ಬಗ್ಗೆ", "ಮೇಲೆ",
}


_GENERIC_NON_TOPIC_TOKENS = {
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december",
    "2020", "2021", "2022", "2023", "2024", "2025", "2026", "2027",
    "rs", "rupees", "crore", "crores", "lakh", "lakhs", "percent", "cent",
    "presents", "announced", "government", "state", "india", "indian", "cost",
    "ಕೋಟಿ", "ಲಕ್ಷ", "ರೂ", "ಸರ್ಕಾರ", "ಭಾರತ",
}


class EvidenceRankingService:
    """Reranks candidates, checks entity/number/temporal overlap, and filters irrelevant records."""

    def _content_tokens(self, text: str) -> set:
        expanded, _ = multilingual_service.expand_cross_lingual_terms(text)
        return {t for t in expanded if len(t) >= 2 and t not in _STOPWORDS}

    def _numeric_tokens(self, text: str) -> set:
        norm = multilingual_service.normalize_text(text)
        return set(re.findall(r"\b\d+(?:\.\d+)?\b", norm))

    def rerank(
        self,
        claim_text: str,
        claim_entities: Dict[str, Any],
        candidates: List[Dict[str, Any]],
        max_results: int = 6,
        min_threshold: float = MIN_RELEVANCE_THRESHOLD,
    ) -> Dict[str, Any]:
        q_tokens = self._content_tokens(claim_text)
        q_nums = self._numeric_tokens(claim_text)
        q_ents = {
            e.lower()
            for k in ("organizations", "locations", "events", "people")
            for e in claim_entities.get(k, [])
        }

        ranked: List[Dict[str, Any]] = []
        rejected_count = 0

        for cand in candidates:
            ev_full = f"{cand.get('evaluated_claim') or ''} {cand.get('excerpt', '')}"
            e_tokens = self._content_tokens(ev_full)
            e_nums = self._numeric_tokens(ev_full)
            ev_ents_dict = claim_service.extract_entities(ev_full)
            e_ents = {
                e.lower()
                for k in ("organizations", "locations", "events", "people")
                for e in ev_ents_dict.get(k, [])
            }

            # Content token recall (fraction of claim content tokens matched in evidence)
            shared_tokens = q_tokens & e_tokens
            token_overlap = len(shared_tokens) / max(1, len(q_tokens))

            # Entity overlap + actor/location conflict guard (B1: prevent similar-vocabulary different-actor matches)
            shared_ents = q_ents & e_ents
            entity_overlap = len(shared_ents) / max(1, len(q_ents)) if q_ents else 0.0
            q_specific_locs = {e.lower() for e in claim_entities.get("locations", []) if e.lower() not in ("india", "ಭಾರತ")}
            e_specific_locs = {e.lower() for e in ev_ents_dict.get("locations", []) if e.lower() not in ("india", "ಭಾರತ")}
            q_specific_orgs = {e.lower() for e in claim_entities.get("organizations", []) if e.lower() not in ("government", "ಸರ್ಕಾರ")}
            e_specific_orgs = {e.lower() for e in ev_ents_dict.get("organizations", []) if e.lower() not in ("government", "ಸರ್ಕಾರ")}
            location_conflict = bool(q_specific_locs and e_specific_locs and not (q_specific_locs & e_specific_locs))
            actor_conflict = bool(q_specific_orgs and e_specific_orgs and not (q_specific_orgs & e_specific_orgs))
            entity_conflict = location_conflict or actor_conflict

            # Numeric overlap
            shared_nums = q_nums & e_nums
            num_overlap = len(shared_nums) / max(1, len(q_nums)) if q_nums else 0.0

            # Temporal check
            temporal = source_validation_service.check_temporal_validity(
                claim_entities.get("dates", []),
                cand.get("publication_date"),
                ev_full,
            )
            temporal_bonus = 0.04 if temporal["is_temporally_valid"] else -0.06
            conflict_penalty = -0.18 if entity_conflict else 0.0

            retrieval_score = float(cand["scores"]["retrieval_score"])
            rerank_score = (
                0.52 * retrieval_score
                + 0.28 * token_overlap
                + 0.14 * entity_overlap
                + 0.06 * num_overlap
                + temporal_bonus
                + conflict_penalty
            )
            rerank_score = max(0.0, min(1.0, rerank_score))

            # Strict relevance gate: prevent unrelated evidence matching on generic words/years/units or swapped actors/locations
            substantive_shared = shared_tokens - _GENERIC_NON_TOPIC_TOKENS
            if entity_conflict:
                rejected_count += 1
                continue
            has_meaningful_overlap = (
                len(substantive_shared) >= 2
                or (len(shared_ents) >= 1 and len(substantive_shared) >= 1)
                or (len(shared_ents) >= 2)
                or (len(substantive_shared) == 1 and retrieval_score >= 0.42 and token_overlap >= 0.20)
            )
            if rerank_score < min_threshold or not has_meaningful_overlap or (token_overlap < MIN_TOKEN_OR_ENTITY_FLOOR and entity_overlap == 0.0):
                rejected_count += 1
                continue

            enriched = dict(cand)
            enriched["temporal_check"] = temporal
            enriched["citation_verification"] = source_validation_service.verify_citation_metadata(enriched)
            enriched["overlap_signals"] = {
                "shared_tokens": sorted(list(shared_tokens))[:12],
                "token_overlap_ratio": round(token_overlap, 4),
                "shared_entities": sorted(list(shared_ents)),
                "entity_overlap_ratio": round(entity_overlap, 4),
                "entity_conflict_detected": entity_conflict,
                "shared_numbers": sorted(list(shared_nums)),
                "claim_numbers": sorted(list(q_nums)),
                "evidence_numbers": sorted(list(e_nums))[:12],
            }
            enriched["scores"] = dict(cand["scores"])
            enriched["scores"]["rerank_score"] = round(rerank_score, 4)
            ranked.append(enriched)

        ranked.sort(key=lambda x: x["scores"]["rerank_score"], reverse=True)

        # Apply source independence & lineage clustering
        annotated, independence_summary = source_validation_service.assess_evidence_independence(
            ranked[:max_results]
        )

        return {
            "relevant_passages": annotated,
            "rejected_below_threshold": rejected_count,
            "relevance_threshold": min_threshold,
            "independence_summary": independence_summary,
        }


evidence_ranking_service = EvidenceRankingService()
