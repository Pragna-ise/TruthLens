"""
TruthLens 2.0 Innovation 2: Cross-Lingual Claim Consistency Service (Part 8 & 9)
--------------------------------------------------------------------------------
Compares English and Kannada versions of reporting or claims on the same event/topic.
Identifies concrete, verifiable differences in:
  - Numerical values & quantities
  - Dates / years
  - Named entities (organizations, locations, events)
  - Universal / scope quantifiers ("all", "100%", "ಎಲ್ಲಾ") present in one version but absent in the other
  - Negation / polarity inversion

CRITICAL INTEGRITY RULE:
- Never labels editorial phrasing or translation differences as misinformation without
  factual/numerical/entity/scope discrepancy.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Set

from .claim_service import claim_service
from .inference_service import inference_service
from .multilingual_service import multilingual_service


def _extract_normalized_numbers(text: str) -> Set[str]:
    norm = multilingual_service.normalize_text(text)
    nums = set(re.findall(r"\b\d+(?:\.\d+)?\b", norm))
    # Exclude pure 4-digit years from general numeric set (handled under dates)
    return {n for n in nums if not re.fullmatch(r"(?:19|20)\d{2}", n)}


def _canonicalize_entities(entities: Dict[str, Any], raw_text: str) -> Set[str]:
    """Map Kannada/English entities into a shared canonical lower-case set for fair comparison."""
    canon: Set[str] = set()
    for k in ("organizations", "locations", "events", "people"):
        for item in entities.get(k, []):
            canon.add(item.lower())
    _, cl_map = multilingual_service.expand_cross_lingual_terms(raw_text)
    for src, targets in cl_map.items():
        for t in targets:
            if t in (
                "karnataka", "bengaluru", "india", "cauvery", "wayanad", "neet",
                "chandrayaan", "isro", "ayodhya", "tamil nadu", "supreme court",
                "gst", "budget", "police", "curfew", "loan waiver", "guarantee",
            ):
                canon.add(t)
    return canon


class CrossLingualConsistencyService:
    """Compares English and Kannada claims/reports for factual vs editorial consistency."""

    def compare(
        self,
        text_a: str,
        text_b: str,
        label_a: str = "Source A",
        label_b: str = "Source B",
    ) -> Dict[str, Any]:
        norm_a = multilingual_service.normalize_text(text_a)
        norm_b = multilingual_service.normalize_text(text_b)

        lang_a = multilingual_service.detect_language(norm_a)
        lang_b = multilingual_service.detect_language(norm_b)

        ents_a = claim_service.extract_entities(norm_a)
        ents_b = claim_service.extract_entities(norm_b)

        # Cross-lingual lexical alignment
        exp_a, map_a = multilingual_service.expand_cross_lingual_terms(norm_a)
        exp_b, map_b = multilingual_service.expand_cross_lingual_terms(norm_b)
        set_a = {t for t in exp_a if len(t) >= 2}
        set_b = {t for t in exp_b if len(t) >= 2}
        lexical_overlap = len(set_a & set_b) / max(1, len(set_a | set_b))

        # Optional dense neural similarity via InferenceService
        sim_res = inference_service.compute_similarity(norm_a, norm_b)
        semantic_sim = sim_res.get("cosine_similarity") if sim_res.get("available") else None

        # 1. Numbers comparison
        nums_a = _extract_normalized_numbers(norm_a)
        nums_b = _extract_normalized_numbers(norm_b)
        shared_nums = sorted(nums_a & nums_b)
        only_a_nums = sorted(nums_a - nums_b)
        only_b_nums = sorted(nums_b - nums_a)

        # 2. Dates comparison
        dates_a = set(ents_a.get("dates", []))
        dates_b = set(ents_b.get("dates", []))
        shared_dates = sorted(dates_a & dates_b)
        only_a_dates = sorted(dates_a - dates_b)
        only_b_dates = sorted(dates_b - dates_a)

        # 3. Canonical entities comparison
        canon_a = _canonicalize_entities(ents_a, norm_a)
        canon_b = _canonicalize_entities(ents_b, norm_b)
        shared_ents = sorted(canon_a & canon_b)
        only_a_ents = sorted(canon_a - canon_b)
        only_b_ents = sorted(canon_b - canon_a)

        # 4. Scope / Universal Quantifiers comparison
        quant_a = ents_a.get("universal_quantifiers", [])
        quant_b = ents_b.get("universal_quantifiers", [])

        # 5. Negation / Polarity comparison
        neg_a = bool(ents_a.get("negation_cues"))
        neg_b = bool(ents_b.get("negation_cues"))
        polarity_diverges = neg_a != neg_b

        # Classify discrepancies carefully (separate factual discrepancies from editorial phrasing!)
        factual_differences: List[Dict[str, Any]] = []
        contextual_differences: List[Dict[str, Any]] = []

        if (only_a_nums and only_b_nums) and not shared_nums:
            factual_differences.append(
                {
                    "type": "numerical_discrepancy",
                    "severity": "high",
                    "detail": f"{label_a} cites figures {only_a_nums}, whereas {label_b} cites different figures {only_b_nums}.",
                }
            )
        elif only_a_nums or only_b_nums:
            contextual_differences.append(
                {
                    "type": "missing_numerical_detail",
                    "severity": "medium",
                    "detail": (
                        f"Numerical details appear in only one version "
                        f"({label_a} only: {only_a_nums or 'none'}; {label_b} only: {only_b_nums or 'none'})."
                    ),
                }
            )

        if only_a_dates and only_b_dates and not shared_dates:
            factual_differences.append(
                {
                    "type": "date_discrepancy",
                    "severity": "high",
                    "detail": f"Different dates referenced: {label_a} mentions {only_a_dates} vs {label_b} mentions {only_b_dates}.",
                }
            )

        if polarity_diverges and (lexical_overlap >= 0.15 or shared_ents):
            factual_differences.append(
                {
                    "type": "polarity_or_negation_difference",
                    "severity": "high",
                    "detail": (
                        f"One text contains negation/denial markers ({label_a if neg_a else label_b}) "
                        f"while the other states the proposition affirmatively."
                    ),
                }
            )

        if bool(quant_a) != bool(quant_b):
            contextual_differences.append(
                {
                    "type": "scope_quantifier_asymmetry",
                    "severity": "medium",
                    "detail": (
                        f"Universal/absolute scope phrasing ({quant_a or quant_b}) appears in "
                        f"{label_a if quant_a else label_b} but is absent in the other version."
                    ),
                }
            )

        if only_a_ents or only_b_ents:
            contextual_differences.append(
                {
                    "type": "entity_or_context_omission",
                    "severity": "low",
                    "detail": (
                        f"Entities unique to {label_a}: {only_a_ents or 'none'}; "
                        f"unique to {label_b}: {only_b_ents or 'none'}."
                    ),
                }
            )

        # Determine overall consistency classification honestly
        same_topic = lexical_overlap >= 0.14 or len(shared_ents) >= 1 or (semantic_sim is not None and semantic_sim >= 0.55)

        if not same_topic:
            consistency_status = "DIFFERENT_TOPICS"
            summary = (
                "The two texts appear to cover different topics or entities with minimal shared factual overlap; "
                "direct factual consistency cannot be assumed."
            )
        elif factual_differences:
            consistency_status = "FACTUAL_DISCREPANCY_DETECTED"
            summary = (
                f"Detected {len(factual_differences)} substantive factual/numerical/polarity difference(s) "
                f"between {label_a} ({lang_a['name']}) and {label_b} ({lang_b['name']}). "
                "Verify against primary records before treating either version as accurate."
            )
        elif contextual_differences:
            consistency_status = "CONTEXTUAL_OR_EDITORIAL_DIFFERENCE"
            summary = (
                f"Core topic aligns across {label_a} ({lang_a['name']}) and {label_b} ({lang_b['name']}), "
                f"with {len(contextual_differences)} contextual/scope difference(s). "
                "Editorial or translation phrasing differences are NOT flagged as misinformation without contradicting primary evidence."
            )
        else:
            consistency_status = "CONSISTENT"
            summary = (
                f"Both {label_a} ({lang_a['name']}) and {label_b} ({lang_b['name']}) align on core entities, "
                "figures, and polarity without detected factual discrepancies."
            )

        return {
            "consistency_status": consistency_status,
            "same_topic_aligned": same_topic,
            "summary": summary,
            "source_a": {"label": label_a, "language": lang_a, "text": norm_a},
            "source_b": {"label": label_b, "language": lang_b, "text": norm_b},
            "alignment_metrics": {
                "cross_lingual_lexical_overlap": round(lexical_overlap, 4),
                "neural_semantic_similarity": semantic_sim,
                "neural_model_used": sim_res.get("available", False),
                "shared_entities": shared_ents,
                "shared_numbers": shared_nums,
                "shared_dates": shared_dates,
            },
            "factual_differences": factual_differences,
            "contextual_differences": contextual_differences,
            "cross_lingual_mappings": {**map_a, **map_b},
            "editorial_caveat": (
                "Cross-lingual comparison distinguishes verifiable numerical, date, and polarity discrepancies "
                "from normal translation or editorial emphasis differences."
            ),
        }


cross_lingual_service = CrossLingualConsistencyService()
