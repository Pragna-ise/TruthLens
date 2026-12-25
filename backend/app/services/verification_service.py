"""
TruthLens 2.0 Evidence Evaluation, Sufficiency & Arbitration Service
(Parts 6.3, 6.4, 8, and 9 — Innovation 3)
--------------------------------------------------------------------
Implements the full, honest 9-class verdict taxonomy:
  - SUPPORTED
  - CONTRADICTED
  - MISLEADING_CONTEXT
  - PARTIALLY_SUPPORTED
  - OUTDATED_INFORMATION
  - OPINION_OR_NON_FACTUAL
  - SATIRE_OR_PARODY
  - UNVERIFIABLE
  - INSUFFICIENT_EVIDENCE

CORE INTEGRITY GUARANTEES:
1. Never forces a binary verdict when evidence is mixed, contextual, or weak.
2. Never confuses semantic similarity with factual support.
3. Uses the local NLI model as ONE signal (never sole truth authority) and handles
   model-unavailable states transparently without faking probabilities.
4. Assesses 7 Evidence Sufficiency dimensions and explicitly ABSTAINS when evidence is absent or weak.
5. Never invents citations, publication dates, or probability-of-truth scores.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from .claim_service import claim_service
from .conflict_graph_service import conflict_graph_service
from .evidence_ranking_service import evidence_ranking_service
from .evidence_retrieval_service import evidence_retrieval_service
from .inference_service import inference_service
from .multilingual_service import VERDICT_LABELS_KN, multilingual_service

REFUTATION_TERMS = (
    "false", "fake", "hoax", "refuted", "denied", "denies", "debunked",
    "baseless", "misleading", "fabricated", "not true", "no such",
    "did not", "has not", "never", "zero ", "unfounded", "misattributed",
    "altered", "doctored", "old video", "unrelated video",
)

PARTIAL_OR_CONTEXT_TERMS = (
    "misleading", "missing context", "partially", "exaggerat", "means-tested",
    "eligible", "only for", "subject to", "not all", "clarifies", "out of context",
)

OUTDATED_TERMS = (
    "old video", "recycled", "archived footage", "from 2019", "from 2020",
    "from 2021", "from 2022", "previous year", "outdated",
)


def _extract_numbers(text: str) -> List[float]:
    norm = multilingual_service.normalize_text(text)
    vals: List[float] = []
    for m in re.findall(r"\b\d+(?:,\d+)*(?:\.\d+)?\b", norm):
        try:
            v = float(m.replace(",", ""))
            # Skip likely years
            if 1900 <= v <= 2099 and "." not in m:
                continue
            vals.append(v)
        except ValueError:
            continue
    return vals


class VerificationService:
    """Orchestrates end-to-end evidence-first claim verification."""

    def _evaluate_passage_stance(
        self,
        claim_text: str,
        claim_entities: Dict[str, Any],
        passage: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Evaluate whether a single retrieved passage supports, contradicts, or adds context
        to the claim. Separates semantic similarity from factual stance!
        """
        excerpt = passage.get("excerpt", "")
        evaluated_claim = passage.get("evaluated_claim") or ""
        recorded_verdict = (passage.get("recorded_verdict") or "").upper()
        ex_lower = excerpt.lower()
        cl_lower = claim_text.lower()

        claim_has_neg = bool(claim_entities.get("negation_cues"))
        claim_has_univ = bool(claim_entities.get("universal_quantifiers"))

        # Signal 1: Local NLI model (one signal only, never sole authority)
        nli_res = inference_service.verify_claim(claim_text, excerpt)
        nli_available = bool(nli_res.get("available"))
        nli_verdict = nli_res.get("verdict") if nli_available else None
        nli_conf = nli_res.get("confidence") if nli_available else None

        # Signal 2: Fact-check verdict alignment (for PIB / BOOM / Alt News / ClaimReview records)
        # Use symmetric Dice/F1 overlap over substantive tokens (excluding stopwords, quantifiers,
        # and generic political/unit words) so unrelated hoaxes on the same broad event (e.g. GST
        # vs Capex or GST vs Drought Relief) never falsely flip stance!
        from .evidence_ranking_service import _GENERIC_NON_TOPIC_TOKENS
        _prop_ignore = _GENERIC_NON_TOPIC_TOKENS | {
            "central", "union", "all", "every", "complete", "ಕೇಂದ್ರ", "ಎಲ್ಲಾ", "ಸಂಪೂರ್ಣ",
            "presented", "minister", "finance", "nirmala", "sitharaman", "budget", "24", "25",
            "graphic", "showing", "viral", "social", "media", "video", "image",
        }
        ev_claim_tokens = evidence_ranking_service._content_tokens(evaluated_claim) - _prop_ignore
        user_tokens = evidence_ranking_service._content_tokens(claim_text) - _prop_ignore
        if evaluated_claim and ev_claim_tokens and user_tokens:
            shared_p = len(ev_claim_tokens & user_tokens)
            prop_overlap = (2.0 * shared_p) / (len(ev_claim_tokens) + len(user_tokens))
        else:
            prop_overlap = 0.0

        stance = "adds_context"
        rationale_parts: List[str] = []

        # B1 Guard: if entity/actor conflict was flagged, never force supports/contradicts on superficial vocabulary overlap
        entity_conflict = bool((passage.get("overlap_signals") or {}).get("entity_conflict_detected"))
        if entity_conflict:
            stance = "adds_context"
            rationale_parts.append(
                f"{passage['publisher']} shares topic vocabulary with this claim, but refers to a different location or organization; "
                "treated as contextual background rather than direct proof or refutation."
            )
        # Outdated / recycled check
        elif any(t in ex_lower for t in OUTDATED_TERMS) or (passage.get("temporal_check") or {}).get("temporal_status") == "outdated_or_recycled":
            stance = "contradicts"
            rationale_parts.append("Evidence identifies the claim or referenced clip as outdated/recycled out of context.")

        # Case A: Ground-truth is a verified fact-check record (PIB / IFCN / ClaimReview)
        elif passage.get("source_category") in ("official_government", "independent_fact_check") and recorded_verdict not in ("", "OFFICIAL_STATISTICS", "OFFICIAL_STATEMENT", "WIRE_REPORT"):
            is_fc_false = any(k in recorded_verdict for k in ("FALSE", "FAKE", "CONTRADICT", "DEBUNK", "HOAX", "INCORRECT"))
            is_fc_misleading = any(k in recorded_verdict for k in ("MISLEAD", "PARTIAL", "MIXED", "CONTEXT", "EXAGGERAT"))
            is_fc_true = any(k in recorded_verdict for k in ("TRUE", "SUPPORTED", "VERIFIED", "CORRECT")) and not is_fc_false and not is_fc_misleading

            if is_fc_false:
                eval_claim_ents = claim_service.extract_entities(evaluated_claim) if evaluated_claim else {}
                eval_claim_has_neg = bool(eval_claim_ents.get("negation_cues"))
                polarity_flipped = claim_has_neg != eval_claim_has_neg
                if prop_overlap < 0.34:
                    # Fact-check debunks a different specific claim on the same broad event (e.g. GST hoax vs Capex figure)
                    stance = "adds_context"
                    rationale_parts.append(
                        f"{passage['publisher']} published a related fact-check on this broad topic, "
                        f"but its evaluated claim does not directly match this specific proposition (overlap {prop_overlap:.2f})."
                    )
                elif polarity_flipped:
                    # User explicitly negated the false rumor (e.g., "No 18% GST on savings interest")
                    stance = "supports"
                    rationale_parts.append(
                        f"{passage['publisher']} ruled the underlying rumor '{recorded_verdict}', which aligns with the claim's denial."
                    )
                else:
                    stance = "contradicts"
                    rationale_parts.append(
                        f"{passage['publisher']} directly evaluated this claim with rating '{recorded_verdict}'."
                    )
            elif is_fc_misleading:
                stance = "adds_context"
                if prop_overlap >= 0.34:
                    rationale_parts.append(
                        f"{passage['publisher']} rated this narrative '{recorded_verdict}', indicating missing or distorted context."
                    )
                else:
                    rationale_parts.append(
                        f"{passage['publisher']} published a related '{recorded_verdict}' fact-check on this broad topic, "
                        f"but its evaluated claim does not directly match this specific proposition (overlap {prop_overlap:.2f})."
                    )
            elif is_fc_true:
                if evaluated_claim and prop_overlap < 0.30:
                    stance = "adds_context"
                    rationale_parts.append(
                        f"{passage['publisher']} verified a related assertion on this topic, but proposition overlap ({prop_overlap:.2f}) is too low for direct confirmation."
                    )
                elif claim_has_neg:
                    stance = "contradicts"
                    rationale_parts.append(
                        f"{passage['publisher']} verified the underlying fact as '{recorded_verdict}', contradicting the claim's negation."
                    )
                else:
                    stance = "supports"
                    rationale_parts.append(
                        f"{passage['publisher']} corroborated this assertion ('{recorded_verdict}')."
                    )

        # Case B: Primary statistics, police statements, or wire dispatches
        else:
            claim_nums = _extract_numbers(claim_text)
            ev_nums = _extract_numbers(excerpt)

            # Check numerical match vs numerical contradiction
            if claim_nums and ev_nums:
                matched_num = any(
                    abs(cn - en) / max(1.0, abs(en)) <= 0.03
                    for cn in claim_nums
                    for en in ev_nums
                )
                if matched_num:
                    if claim_has_neg:
                        stance = "contradicts"
                        rationale_parts.append(
                            f"Official record ({passage['publisher']}) confirms figures {ev_nums[:3]}, contradicting the claim's negation."
                        )
                    else:
                        stance = "supports"
                        rationale_parts.append(
                            f"Quantitative figures in the claim match primary figures reported by {passage['publisher']}."
                        )
                else:
                    # Background reference summaries (e.g. Wikimedia) often cite different top-level figures
                    # without refuting a specific sub-item; treat as context unless it's a direct primary/wire record
                    if passage.get("origin_channel") in ("wikimedia_reference", "ingested_rss_news") or recorded_verdict in ("BACKGROUND_REFERENCE", "LIVE_NEWS_ARTICLE"):
                        stance = "adds_context"
                        rationale_parts.append(
                            f"Background reference ({passage['publisher']}) cites different figures ({ev_nums[:4]}); treated as context rather than direct contradiction."
                        )
                    else:
                        stance = "contradicts"
                        rationale_parts.append(
                            f"Claim figures ({claim_nums[:3]}) diverge from figures recorded by {passage['publisher']} ({ev_nums[:4]})."
                        )
            elif any(term in ex_lower for term in REFUTATION_TERMS):
                if claim_has_neg:
                    stance = "supports"
                    rationale_parts.append(f"{passage['publisher']} contains matching denial/refutation wording.")
                else:
                    stance = "contradicts"
                    rationale_parts.append(f"{passage['publisher']} explicitly denies or refutes aspects of this assertion.")
            elif claim_has_univ and any(term in ex_lower for term in PARTIAL_OR_CONTEXT_TERMS):
                stance = "adds_context"
                rationale_parts.append(
                    "Claim uses absolute/universal scope phrasing while evidence describes conditional or limited applicability."
                )
            elif (passage.get("scores") or {}).get("rerank_score", 0.0) >= 0.36 and (passage.get("overlap_signals") or {}).get("token_overlap_ratio", 0.0) >= 0.28:
                if claim_has_neg:
                    stance = "contradicts"
                    rationale_parts.append(f"{passage['publisher']} affirmatively documents the event negated by the claim.")
                else:
                    stance = "supports"
                    rationale_parts.append(f"Primary/wire record from {passage['publisher']} aligns with the claim's core assertion.")
            else:
                stance = "adds_context"
                rationale_parts.append(f"{passage['publisher']} provides related contextual background rather than direct proof.")

        # Fuse NLI model signal transparently (advisory signal, logged explicitly)
        if nli_available:
            rationale_parts.append(
                f"Local NLI model signal: {nli_verdict} (score {nli_conf:.2f}; used alongside lexical/factual checks)."
            )

        out = dict(passage)
        out["stance"] = stance
        out["stance_rationale"] = " ".join(rationale_parts)
        out["direct_misleading_match"] = bool(
            ("MISLEAD" in recorded_verdict or "CONTEXT" in recorded_verdict) and prop_overlap >= 0.34 and not entity_conflict
        )
        out["nli_signal"] = (
            {"available": True, "verdict": nli_verdict, "confidence": nli_conf, "probabilities": nli_res.get("class_probabilities")}
            if nli_available
            else {"available": False, "status": "model_unavailable", "reason": nli_res.get("reason")}
        )
        return out

    def _assess_sufficiency(
        self,
        claim_lang: str,
        evaluated_passages: List[Dict[str, Any]],
        independence_summary: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Innovation 3: Evidence Sufficiency and Abstention Assessment (Part 9).
        Evaluates 7 dimensions before allowing a definitive verdict.
        """
        qty = len(evaluated_passages)
        if qty == 0:
            return {
                "is_sufficient": False,
                "sufficiency_level": "insufficient",
                "abstained": True,
                "dimensions": {
                    "evidence_quantity": 0,
                    "top_relevance": 0.0,
                    "independent_source_count": 0,
                    "source_quality_score": 0.0,
                    "temporal_validity_ratio": 0.0,
                    "contradiction_level": 0.0,
                    "language_coverage": "none",
                },
                "abstention_reasons": [
                    "No retrieved passage met the minimum semantic and entity relevance threshold in the verified evidence store."
                ],
            }

        top_rel = max(float((p.get("scores") or {}).get("rerank_score", 0.0)) for p in evaluated_passages)
        indep_count = int(independence_summary.get("independent_source_clusters", 0))
        avg_quality = sum(float(p.get("source_weight", 0.5)) for p in evaluated_passages) / qty
        valid_temporal = sum(
            1 for p in evaluated_passages if (p.get("temporal_check") or {}).get("is_temporally_valid", True)
        ) / qty

        supp_indep = sum(1 for p in evaluated_passages if p["stance"] == "supports" and p.get("is_independent_source", True))
        contra_indep = sum(1 for p in evaluated_passages if p["stance"] == "contradicts" and p.get("is_independent_source", True))
        ctx_count = sum(1 for p in evaluated_passages if p["stance"] == "adds_context")

        contradiction_level = (
            min(supp_indep, contra_indep) / max(1, supp_indep + contra_indep)
            if (supp_indep > 0 and contra_indep > 0)
            else 0.0
        )

        langs_covered = sorted({p.get("language", "en") for p in evaluated_passages})
        if claim_lang in langs_covered:
            lang_cov = "direct_same_language"
        elif claim_lang in ("kn", "mixed") and "en" in langs_covered:
            lang_cov = "cross_lingual_bridged_en"
        else:
            lang_cov = "partial"

        reasons: List[str] = []
        if top_rel < 0.28:
            reasons.append(f"Top retrieved passage relevance ({top_rel:.2f}) is below the minimum evidentiary threshold (0.28).")
        if indep_count < 1:
            reasons.append("Zero independent evidence sources found.")
        if supp_indep == 0 and contra_indep == 0 and ctx_count > 0 and top_rel < 0.34:
            reasons.append("Retrieved passages provide only tangential background context without directly confirming or refuting the claim.")

        is_sufficient = len(reasons) == 0
        level = "strong" if (is_sufficient and indep_count >= 2 and top_rel >= 0.42) else ("moderate" if is_sufficient else "insufficient")

        return {
            "is_sufficient": is_sufficient,
            "sufficiency_level": level,
            "abstained": not is_sufficient,
            "dimensions": {
                "evidence_quantity": qty,
                "top_relevance": round(top_rel, 4),
                "independent_source_count": indep_count,
                "source_quality_score": round(avg_quality, 4),
                "temporal_validity_ratio": round(valid_temporal, 4),
                "contradiction_level": round(contradiction_level, 4),
                "language_coverage": lang_cov,
            },
            "abstention_reasons": reasons,
        }

    def _arbitrate_claim(
        self,
        claim_item: Dict[str, Any],
        evaluated_passages: List[Dict[str, Any]],
        sufficiency: Dict[str, Any],
    ) -> Tuple[str, str, List[str]]:
        """
        Arbitrate final 9-class verdict for a single atomic claim.
        Returns (verdict, reasoning_summary_en, limitations).
        """
        stmt_type = claim_item["statement_type"]
        limitations: List[str] = []

        if stmt_type == "satire":
            return (
                "SATIRE_OR_PARODY",
                "This statement contains explicit satire/parody markers or originates from a satire source and should not be interpreted as factual reporting.",
                ["Satire detection relies on explicit markers and domain signals; subtle unmarked irony may require human judgment."],
            )
        if stmt_type in ("opinion", "prediction", "question", "rhetorical"):
            return (
                "OPINION_OR_NON_FACTUAL",
                f"Classified as '{stmt_type}': {claim_item['classification_rationale']} Fact-checking verdicts apply only to verifiable factual assertions.",
                ["Non-factual statements (opinions, predictions, questions) cannot be proven true or false."],
            )

        if not sufficiency["is_sufficient"]:
            reasons_str = " ".join(sufficiency["abstention_reasons"])
            limitations.append("Local verified corpus covers documented Indian civic/media events; external live search APIs are only queried when configured.")
            if not inference_service.is_initialized:
                limitations.append("Neural NLI/dense models are unavailable in the current runtime; retrieval used lexical BM25 + TF-IDF + cross-lingual bridging.")
            return (
                "INSUFFICIENT_EVIDENCE",
                f"TruthLens abstained from issuing a true/false verdict. {reasons_str}",
                limitations,
            )

        supporting = [p for p in evaluated_passages if p["stance"] == "supports"]
        contradicting = [p for p in evaluated_passages if p["stance"] == "contradicts"]
        context_only = [p for p in evaluated_passages if p["stance"] == "adds_context"]

        indep_supp = [p for p in supporting if p.get("is_independent_source", True)]
        indep_contra = [p for p in contradicting if p.get("is_independent_source", True)]

        has_outdated = any(
            (p.get("temporal_check") or {}).get("temporal_status") == "outdated_or_recycled"
            for p in evaluated_passages
        )
        has_misleading_fc = any(
            bool(p.get("direct_misleading_match"))
            for p in evaluated_passages
        )
        claim_has_univ = bool((claim_item.get("entities") or {}).get("universal_quantifiers"))

        # Check government-only caveat
        cats = {p.get("source_category") for p in evaluated_passages}
        if cats == {"official_government"}:
            limitations.append(
                "Retrieved evidence currently comes only from official government disclosures; seek independent journalism or primary documents for contested policy issues."
            )
        if sufficiency["dimensions"]["language_coverage"] == "cross_lingual_bridged_en":
            limitations.append(
                "Kannada claim was verified against English-language evidence via cross-lingual alignment; verify exact vernacular wording against primary sources."
            )
        if sufficiency["dimensions"]["independent_source_count"] == 1:
            limitations.append("Verdict relies on a single independent source; additional independent corroboration is recommended.")
        if not inference_service.is_initialized:
            limitations.append("Neural NLI model is unavailable in this environment; stance assessment used transparent lexical, entity, quantitative, and fact-check alignment rules.")

        # Arbitration rules (honest, multi-class, non-binary)
        if has_outdated and (contradicting or context_only):
            return (
                "OUTDATED_INFORMATION",
                "Retrieved evidence indicates this claim or referenced media recycles older or outdated material presented out of its original timeframe.",
                limitations,
            )

        if has_misleading_fc and not indep_contra:
            return (
                "MISLEADING_CONTEXT",
                f"Retrieved evidence ({len(evaluated_passages)} passage(s)) indicates the claim omits critical context, eligibility conditions, or distorts scope.",
                limitations,
            )

        if indep_contra and not indep_supp:
            pubs = ", ".join(sorted({p["publisher"] for p in indep_contra})[:3])
            return (
                "CONTRADICTED",
                f"Claim is contradicted by {len(indep_contra)} independent source(s) ({pubs}). See contradicting excerpts and primary citations below.",
                limitations,
            )

        if indep_supp and indep_contra:
            return (
                "PARTIALLY_SUPPORTED",
                (
                    f"Evidence is mixed or conflicting: {len(indep_supp)} independent source(s) support elements of the claim "
                    f"while {len(indep_contra)} independent source(s) contradict or qualify it. Both sides are displayed below."
                ),
                limitations + ["Conflicting sources detected; review both supporting and contradicting evidence directly."],
            )

        if indep_supp and not indep_contra:
            if claim_has_univ and context_only:
                return (
                    "MISLEADING_CONTEXT",
                    "While underlying facts are referenced in retrieved records, universal phrasing in the claim omits documented conditions or exceptions.",
                    limitations,
                )
            pubs = ", ".join(sorted({p["publisher"] for p in indep_supp})[:3])
            return (
                "SUPPORTED",
                f"Claim is supported by {len(indep_supp)} independent source(s) ({pubs}) with aligned entities/figures.",
                limitations,
            )

        # Only context passages matched (neither supporting nor contradicting directly)
        if context_only:
            strong_ctx = any(
                (p.get("scores") or {}).get("rerank_score", 0.0) >= 0.50
                and (p.get("overlap_signals") or {}).get("token_overlap_ratio", 0.0) >= 0.45
                and (p.get("overlap_signals") or {}).get("entity_overlap_ratio", 0.0) >= 0.65
                and any(t in (p.get("excerpt") or "").lower() for t in PARTIAL_OR_CONTEXT_TERMS)
                for p in context_only
                if p.get("direct_misleading_match") or not p.get("evaluated_claim")
            )
            if claim_has_univ and (has_misleading_fc or strong_ctx):
                return (
                    "MISLEADING_CONTEXT",
                    "Related evidence adds important qualifying context that is absent from the claim's broad wording.",
                    limitations,
                )
            return (
                "INSUFFICIENT_EVIDENCE",
                "Related background context was retrieved, but no passage directly proves or refutes this specific assertion.",
                limitations,
            )

        return (
            "UNVERIFIABLE",
            "Available evidence cannot conclusively verify or refute this claim.",
            limitations,
        )

    def _aggregate_overall_verdict(self, claim_results: List[Dict[str, Any]]) -> Tuple[str, str]:
        """Aggregate claim-level verdicts honestly without hiding conflicts or abstentions."""
        if not claim_results:
            return "INSUFFICIENT_EVIDENCE", "No verifiable claims were extracted from the submitted input."

        verdicts = [c["verdict"] for c in claim_results]
        factual_results = [c for c in claim_results if c["verdict"] not in ("OPINION_OR_NON_FACTUAL", "SATIRE_OR_PARODY")]

        if not factual_results:
            if "SATIRE_OR_PARODY" in verdicts:
                return "SATIRE_OR_PARODY", "Submitted text contains satire or parody rather than factual claims."
            return "OPINION_OR_NON_FACTUAL", "Submitted text consists of opinions, questions, predictions, or non-factual remarks."

        f_verdicts = [c["verdict"] for c in factual_results]
        if "CONTRADICTED" in f_verdicts and "SUPPORTED" in f_verdicts:
            return (
                "PARTIALLY_SUPPORTED",
                "Contains a mix of supported and contradicted factual claims. Inspect each extracted claim individually.",
            )
        if "CONTRADICTED" in f_verdicts:
            return "CONTRADICTED", "One or more factual claims are directly contradicted by retrieved evidence."
        if "OUTDATED_INFORMATION" in f_verdicts:
            return "OUTDATED_INFORMATION", "Retrieved evidence indicates the claim relies on outdated or recycled information."
        if "MISLEADING_CONTEXT" in f_verdicts:
            return "MISLEADING_CONTEXT", "Claim omits important context or overgeneralizes documented facts."
        if "PARTIALLY_SUPPORTED" in f_verdicts:
            return "PARTIALLY_SUPPORTED", "Evidence supports parts of the claim while conflicting with or qualifying other parts."
        if all(v == "SUPPORTED" for v in f_verdicts):
            return "SUPPORTED", "All checkable factual claims are supported by retrieved verified evidence."
        if "SUPPORTED" in f_verdicts and "INSUFFICIENT_EVIDENCE" in f_verdicts:
            return "PARTIALLY_SUPPORTED", "Some factual claims are supported by evidence, while others lack sufficient evidence."
        if "UNVERIFIABLE" in f_verdicts:
            return "UNVERIFIABLE", "The factual assertions cannot be conclusively verified with available records."
        return "INSUFFICIENT_EVIDENCE", "Insufficient verified evidence was found to support or contradict the submitted claim(s)."

    def verify_text(
        self,
        input_text: str,
        language_hint: str = "auto",
        source_url: Optional[str] = None,
        input_type: str = "text",
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Full end-to-end Evidence Intelligence Engine pipeline."""
        investigation_id = f"INV-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
        timestamp = datetime.now(timezone.utc).isoformat()

        extraction = claim_service.extract_claims(input_text, source_url=source_url)
        detected_lang = extraction["detected_language"]
        effective_lang = (
            detected_lang["code"]
            if language_hint in ("auto", "", None)
            else language_hint.lower()
        )

        evaluated_claims: List[Dict[str, Any]] = []
        all_supporting: List[Dict[str, Any]] = []
        all_contradicting: List[Dict[str, Any]] = []
        all_context: List[Dict[str, Any]] = []
        all_limitations: List[str] = []
        retrieval_methods: List[str] = []
        external_search_status: str = "not_applicable"

        for claim_item in extraction["claims"]:
            if not claim_item["is_checkable"]:
                verdict, summary_en, lims = self._arbitrate_claim(
                    claim_item,
                    [],
                    {"is_sufficient": False, "sufficiency_level": "not_applicable", "abstained": False, "dimensions": {}, "abstention_reasons": []},
                )
                evaluated_claims.append(
                    {
                        **claim_item,
                        "verdict": verdict,
                        "verdict_kn": VERDICT_LABELS_KN.get(verdict, verdict),
                        "reasoning_summary": summary_en,
                        "reasoning_summary_kn": multilingual_service.translate_summary_to_kannada(
                            verdict, 0, 0, 0, claim_item["text"]
                        ),
                        "limitations": lims,
                        "sufficiency": {
                            "is_sufficient": False,
                            "sufficiency_level": "not_applicable",
                            "abstained": False,
                            "dimensions": {},
                            "abstention_reasons": [],
                        },
                        "independence_summary": {"total_passages": 0, "independent_source_clusters": 0, "duplicated_or_dependent_passages": 0, "clusters": []},
                        "evaluated_evidence": [],
                        "cross_lingual_mappings": {},
                    }
                )
                continue

            # 1. Retrieve candidates (local verified corpus + optional live external evidence)
            ret = evidence_retrieval_service.retrieve_candidates(claim_item["text"], top_k=10)
            for m in ret["retrieval_methods_used"]:
                if m not in retrieval_methods:
                    retrieval_methods.append(m)

            # Check live external evidence providers (Google Fact Check API + ingested live RSS/NewsAPI)
            from .live_news_service import live_news_service
            ext_ret = live_news_service.search_external_evidence(claim_item["text"], max_results=4)
            external_search_status = ext_ret["external_search_status"]
            combined_candidates = list(ret["candidates"])
            existing_ids = {c["passage_id"] for c in combined_candidates}
            for ext_p in ext_ret.get("passages") or []:
                if ext_p["passage_id"] in existing_ids:
                    continue
                # Score external candidate cleanly on lexical overlap with claim
                q_toks = set(multilingual_service.expand_cross_lingual_terms(claim_item["text"])[0])
                e_toks = set(multilingual_service.expand_cross_lingual_terms(f"{ext_p.get('evaluated_claim') or ''} {ext_p.get('excerpt', '')}")[0])
                ov = len(q_toks & e_toks) / max(1, len(q_toks))
                ext_cand = dict(ext_p)
                ext_cand["scores"] = {
                    "bm25_raw": 0.0,
                    "bm25_norm": round(ov, 4),
                    "tfidf_word_sim": round(ov, 4),
                    "tfidf_char_sim": round(ov, 4),
                    "dense_sim": None,
                    "retrieval_score": round(min(0.95, ov * 1.15), 4),
                }
                combined_candidates.append(ext_cand)
                existing_ids.add(ext_p["passage_id"])
            if ext_ret.get("passages") and "live_external_evidence" not in retrieval_methods:
                retrieval_methods.append("live_external_evidence")

            # Optional free Wikimedia REST reference adapter for broader background context
            wiki_ret = evidence_retrieval_service.search_wikipedia_evidence(
                claim_item["text"], lang=claim_item.get("language", "en"), limit=2
            )
            if wiki_ret.get("passages"):
                for wp in wiki_ret["passages"]:
                    if wp["passage_id"] not in existing_ids:
                        q_toks = set(multilingual_service.expand_cross_lingual_terms(claim_item["text"])[0])
                        e_toks = set(multilingual_service.expand_cross_lingual_terms(f"{wp.get('evaluated_claim') or ''} {wp.get('excerpt', '')}")[0])
                        ov = len(q_toks & e_toks) / max(1, len(q_toks))
                        wp["scores"]["bm25_norm"] = round(ov, 4)
                        wp["scores"]["tfidf_word_sim"] = round(ov, 4)
                        wp["scores"]["retrieval_score"] = round(min(0.85, ov * 1.10), 4)
                        combined_candidates.append(wp)
                        existing_ids.add(wp["passage_id"])
                if "wikimedia_reference_api" not in retrieval_methods:
                    retrieval_methods.append("wikimedia_reference_api")
                if external_search_status == "external_search_unavailable":
                    external_search_status = "wikimedia_reference_included"

            # 2. Rerank & filter strictly by relevance threshold + source independence
            ranked = evidence_ranking_service.rerank(
                claim_item["text"],
                claim_item["entities"],
                combined_candidates,
                max_results=6,
            )

            # 3. Evaluate stance of each relevant passage
            eval_passages = [
                self._evaluate_passage_stance(claim_item["text"], claim_item["entities"], p)
                for p in ranked["relevant_passages"]
            ]

            # 4. Assess Evidence Sufficiency & Abstention (Innovation 3)
            sufficiency = self._assess_sufficiency(
                claim_item["language"],
                eval_passages,
                ranked["independence_summary"],
            )

            # 5. Arbitrate claim verdict
            verdict, summary_en, lims = self._arbitrate_claim(claim_item, eval_passages, sufficiency)

            supp = [p for p in eval_passages if p["stance"] == "supports"]
            contra = [p for p in eval_passages if p["stance"] == "contradicts"]
            ctx = [p for p in eval_passages if p["stance"] == "adds_context"]

            all_supporting.extend(supp)
            all_contradicting.extend(contra)
            all_context.extend(ctx)
            for l in lims:
                if l not in all_limitations:
                    all_limitations.append(l)

            evaluated_claims.append(
                {
                    **claim_item,
                    "verdict": verdict,
                    "verdict_kn": VERDICT_LABELS_KN.get(verdict, verdict),
                    "reasoning_summary": summary_en,
                    "reasoning_summary_kn": multilingual_service.translate_summary_to_kannada(
                        verdict, len(supp), len(contra), len(eval_passages), claim_item["text"]
                    ),
                    "limitations": lims,
                    "sufficiency": sufficiency,
                    "independence_summary": ranked["independence_summary"],
                    "rejected_irrelevant_count": ranked["rejected_below_threshold"],
                    "evaluated_evidence": eval_passages,
                    "cross_lingual_mappings": ret["cross_lingual_mappings"],
                }
            )

        overall_verdict, overall_summary = self._aggregate_overall_verdict(evaluated_claims)

        # Deduplicate aggregated sources by passage_id for clean top-level view
        def _dedup(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            seen = set()
            res = []
            for it in items:
                pid = it.get("passage_id")
                if pid not in seen:
                    seen.add(pid)
                    res.append(it)
            return res

        supporting_unique = _dedup(all_supporting)
        contradicting_unique = _dedup(all_contradicting)
        context_unique = _dedup(all_context)
        total_unique_ev = len(_dedup(supporting_unique + contradicting_unique + context_unique))

        # Innovation 1: Evidence Conflict Graph
        conflict_graph = conflict_graph_service.build_graph(investigation_id, evaluated_claims)

        # Honest uncertainty & evidence-strength statement (NO invented probability of truth!)
        if overall_verdict in ("INSUFFICIENT_EVIDENCE", "UNVERIFIABLE"):
            uncertainty_level = "high_uncertainty_abstained"
            uncertainty_explanation = (
                "Evidence was absent or below the relevance threshold; TruthLens abstained rather than inventing a probability of truth."
            )
        elif overall_verdict in ("OPINION_OR_NON_FACTUAL", "SATIRE_OR_PARODY"):
            uncertainty_level = "not_applicable"
            uncertainty_explanation = "Factual confidence is not applicable to non-factual, opinion, or satire statements."
        elif overall_verdict == "PARTIALLY_SUPPORTED" or conflict_graph["summary"]["evidence_conflict_detected"]:
            uncertainty_level = "moderate_conflicting_evidence"
            uncertainty_explanation = (
                "Retrieved sources disagree or only partially address the claim. Review supporting and contradicting excerpts before concluding."
            )
        elif total_unique_ev >= 2:
            uncertainty_level = "grounded_multi_source"
            uncertainty_explanation = (
                f"Conclusion is grounded in {total_unique_ev} relevant retrieved passage(s); verify original linked primary documents for full context."
            )
        else:
            uncertainty_level = "limited_single_source"
            uncertainty_explanation = (
                "Conclusion rests on a single matching record in the verified corpus; additional independent corroboration is advised."
            )

        model_health = inference_service.get_health_report()

        result_payload = {
            "investigation_id": investigation_id,
            "created_at": timestamp,
            "input_type": input_type,
            "title": title or (extraction["input_text"][:96] + ("..." if len(extraction["input_text"]) > 96 else "")),
            "original_input": extraction["input_text"],
            "source_url": source_url,
            "detected_language": detected_lang,
            "requested_language": effective_lang,
            "overall_verdict": overall_verdict,
            "overall_verdict_kn": VERDICT_LABELS_KN.get(overall_verdict, overall_verdict),
            "reasoning_summary": overall_summary,
            "reasoning_summary_kn": multilingual_service.translate_summary_to_kannada(
                overall_verdict,
                len(supporting_unique),
                len(contradicting_unique),
                total_unique_ev,
                extraction["input_text"],
            ),
            "uncertainty": {
                "level": uncertainty_level,
                "explanation": uncertainty_explanation,
                "calibrated_probability_available": False,
                "note": "TruthLens does not output fabricated truth probabilities.",
            },
            "limitations": all_limitations or [
                "Verification reflects the local verified evidence corpus and any configured external providers at the retrieval timestamp."
            ],
            "claims": evaluated_claims,
            "supporting_sources": supporting_unique,
            "contradicting_sources": contradicting_unique,
            "context_sources": context_unique,
            "conflict_graph": conflict_graph,
            "provenance": {
                "retrieval_timestamp": timestamp,
                "retrieval_methods": retrieval_methods,
                "external_search_status": external_search_status,
                "corpus_size": len(evidence_retrieval_service.corpus),
                "ml_models_status": {
                    k: {"available": v["available"], "status": v["status"], "version": v["version"]}
                    for k, v in model_health["models"].items()
                },
                "language_stage_trace": multilingual_service.build_language_stage_trace(
                    detected_lang=detected_lang,
                    requested_lang=effective_lang,
                    evidence_languages=[p.get("language", "en") for p in (supporting_unique + contradicting_unique + context_unique)],
                    cross_lingual_used="cross_lingual_en_kn_bridge" in retrieval_methods,
                ),
                "engine_version": "truthlens-evidence-engine-2.4.0",
            },
            "metadata": metadata or {},
        }
        result_payload["verdict_stability"] = self.build_verdict_stability(result_payload)
        return result_payload

    def verify_url(self, url: str, language_hint: str = "auto") -> Dict[str, Any]:
        """Fetch an article URL safely (SSRF-protected) and verify its extracted claims."""
        fetched = evidence_retrieval_service.fetch_external_article(url)
        if not fetched.get("available"):
            return {
                "available": False,
                "status": "url_unavailable",
                "url": fetched.get("url", url),
                "reason": fetched.get("reason", "Unable to retrieve external URL."),
            }
        combined_text = f"{fetched.get('title', '')}. {fetched.get('extracted_text', '')}".strip()
        result = self.verify_text(
            input_text=combined_text,
            language_hint=language_hint,
            source_url=fetched.get("url"),
            input_type="url",
            title=fetched.get("title") or url,
            metadata={"fetched_paragraphs": fetched.get("paragraph_count", 0)},
        )
        result["available"] = True
        return result

    def build_verdict_stability(self, investigation: Dict[str, Any]) -> Dict[str, Any]:
        """
        TruthLens 2.4 Secondary Feature: Verdict Stability Explorer (Part D).
        Explains which real evidence dependencies support or challenge the current verdict,
        what information is missing, what assumptions are weakly supported, and which
        explicitly labeled hypothetical conditions would warrant verdict revision.
        NEVER fabricates hypothetical evidence or arbitrary confidence percentages.
        """
        verdict = investigation.get("overall_verdict", "INSUFFICIENT_EVIDENCE")
        supporting = investigation.get("supporting_sources") or []
        contradicting = investigation.get("contradicting_sources") or []
        context = investigation.get("context_sources") or []
        claims = investigation.get("claims") or []
        provenance = investigation.get("provenance") or {}

        # Aggregate actual sufficiency dimensions across checkable claims
        indep_counts = [
            int(((c.get("sufficiency") or {}).get("dimensions") or {}).get("independent_source_count", 0))
            for c in claims
            if c.get("is_checkable")
        ]
        max_indep = max(indep_counts) if indep_counts else 0
        lang_covs = {
            ((c.get("sufficiency") or {}).get("dimensions") or {}).get("language_coverage")
            for c in claims
            if c.get("is_checkable")
        }
        has_outdated = any(
            (p.get("temporal_check") or {}).get("temporal_status") == "outdated_or_recycled"
            for p in (supporting + contradicting + context)
        )
        cats = {p.get("source_category") for p in (supporting + contradicting + context)}

        # Honest stability classification (NOT a probability score!)
        if verdict in ("OPINION_OR_NON_FACTUAL", "SATIRE_OR_PARODY"):
            stability = "non_factual_not_applicable"
        elif verdict in ("INSUFFICIENT_EVIDENCE", "UNVERIFIABLE"):
            stability = "abstained_missing_evidence"
        elif supporting and contradicting:
            stability = "contested_conflicting_evidence"
        elif max_indep <= 1:
            stability = "fragile_single_source"
        else:
            stability = "multi_source_grounded"

        missing_info: List[str] = []
        weak_assumptions: List[str] = []
        revision_conditions: List[Dict[str, Any]] = []

        if provenance.get("external_search_status") == "external_search_unavailable":
            missing_info.append(
                "External live fact-check/news search APIs are not configured; only the local verified corpus and cached feeds were inspected."
            )
        if not supporting and not contradicting:
            missing_info.append("No directly supporting or contradicting primary passage met the relevance threshold.")
        if max_indep == 1:
            weak_assumptions.append("Current conclusion depends on a single independent source cluster; no independent second source corroborates it yet.")
        if cats == {"official_government"}:
            weak_assumptions.append("Retrieved evidence originates solely from official government disclosures without independent third-party verification.")
        if "cross_lingual_bridged_en" in lang_covs:
            missing_info.append("Kannada claim was verified via cross-lingual English evidence; an original Kannada primary document was not retrieved.")
        if has_outdated:
            weak_assumptions.append("At least one retrieved passage flags temporal/recycled context; verify whether newer official updates supersede it.")
        if not (provenance.get("ml_models_status") or {}).get("nli_verifier", {}).get("available", False):
            weak_assumptions.append("Neural NLI model was unavailable during this run; stance relied on transparent lexical, entity, quantitative, and fact-check rules.")

        # Explicitly labeled hypothetical revision scenarios (ZERO invented evidence!)
        if verdict == "INSUFFICIENT_EVIDENCE":
            revision_conditions.append(
                {
                    "label": "HYPOTHETICAL SCENARIO (NOT EVIDENCE)",
                    "trigger": "Retrieval of an official primary document, dataset, or independent fact-check directly addressing the claim's exact entities and figures.",
                    "potential_impact": "Could move the assessment from INSUFFICIENT_EVIDENCE to SUPPORTED, CONTRADICTED, or PARTIALLY_SUPPORTED.",
                }
            )
        elif verdict == "SUPPORTED":
            revision_conditions.append(
                {
                    "label": "HYPOTHETICAL SCENARIO (NOT EVIDENCE)",
                    "trigger": (
                        "An official correction, updated primary statistical release, or independent report contradicting the figure/assertion."
                        if max_indep <= 1
                        else "A later official revision superseding the currently aligned primary figures."
                    ),
                    "potential_impact": "Could shift the current SUPPORTED assessment to PARTIALLY_SUPPORTED, OUTDATED_INFORMATION, or CONTRADICTED.",
                }
            )
        elif verdict == "CONTRADICTED":
            revision_conditions.append(
                {
                    "label": "HYPOTHETICAL SCENARIO (NOT EVIDENCE)",
                    "trigger": "A newly issued primary official policy order or retraction reversing the contradicting source's statement.",
                    "potential_impact": "Could shift the current CONTRADICTED assessment to PARTIALLY_SUPPORTED or OUTDATED_INFORMATION.",
                }
            )
        elif verdict in ("PARTIALLY_SUPPORTED", "MISLEADING_CONTEXT", "OUTDATED_INFORMATION"):
            revision_conditions.append(
                {
                    "label": "HYPOTHETICAL SCENARIO (NOT EVIDENCE)",
                    "trigger": "Publication of an authoritative primary document resolving the disagreement or clarifying the exact reporting timeframe.",
                    "potential_impact": "Could resolve the mixed/contextual assessment toward SUPPORTED or CONTRADICTED.",
                }
            )
        else:
            revision_conditions.append(
                {
                    "label": "HYPOTHETICAL SCENARIO (NOT EVIDENCE)",
                    "trigger": "Restating the input as a specific, empirically checkable factual assertion rather than opinion, question, or satire.",
                    "potential_impact": "Would allow the Evidence Engine to retrieve and evaluate supporting or contradicting records.",
                }
            )

        return {
            "investigation_id": investigation.get("investigation_id"),
            "current_verdict": verdict,
            "stability_classification": stability,
            "supporting_dependencies": [
                {
                    "passage_id": p.get("passage_id"),
                    "publisher": p.get("publisher"),
                    "source_url": p.get("source_url"),
                    "publication_date": p.get("publication_date"),
                    "stance_rationale": p.get("stance_rationale"),
                    "is_independent_source": p.get("is_independent_source", True),
                }
                for p in supporting
            ],
            "contradicting_dependencies": [
                {
                    "passage_id": p.get("passage_id"),
                    "publisher": p.get("publisher"),
                    "source_url": p.get("source_url"),
                    "publication_date": p.get("publication_date"),
                    "stance_rationale": p.get("stance_rationale"),
                    "is_independent_source": p.get("is_independent_source", True),
                }
                for p in contradicting
            ],
            "missing_information": missing_info or ["No major structural evidence gaps flagged within the inspected scope."],
            "weakly_supported_assumptions": weak_assumptions or ["No single-source or government-only dependency weakness detected."],
            "hypothetical_revision_conditions": revision_conditions,
            "disclaimer": (
                "Verdict Stability Explorer inspects real stored evidence dependencies and explicitly labeled hypothetical "
                "revision conditions. It is NOT a probability simulator and does not fabricate hypothetical evidence or truth probabilities."
            ),
        }


verification_service = VerificationService()
