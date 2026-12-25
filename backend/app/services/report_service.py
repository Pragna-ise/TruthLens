"""
TruthLens 2.3 Shareable Report & Explainability Service (Section 15)
--------------------------------------------------------------------
Generates downloadable JSON and Markdown investigation reports where EVERY statement is
explicitly traceable to its origin:
  - [USER_INPUT]         — Submitted claim, URL, caption, or file metadata
  - [RETRIEVED_EVIDENCE] — Actual external/archived source excerpts & URLs (never fabricated)
  - [MODEL_OUTPUT]       — Named ML model signals (MiniLM, ClaimVerifier, Whisper, EasyOCR, YuNet)
  - [HEURISTIC_SIGNAL]   — Deterministic forensic/lexicon/prosody screening cues
  - [SYSTEM_INFERENCE]   — Evidence arbitration, sufficiency & abstention reasoning
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from ..db.database import TruthLensDatabase, db


class ReportService:
    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db

    def get_report_by_token(self, share_token: str) -> Optional[Dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT id, investigation_id, share_token, format, report_snapshot_json, created_at
                FROM reports WHERE share_token = ?
                """,
                (share_token,),
            ).fetchone()
            if not row:
                return None
            return {
                "report_id": row["id"],
                "investigation_id": row["investigation_id"],
                "share_token": row["share_token"],
                "created_at": row["created_at"],
                "investigation": json.loads(row["report_snapshot_json"]),
            }

    def render_markdown(self, report_data: Dict[str, Any]) -> str:
        inv = report_data["investigation"]
        prov = inv.get("provenance") or {}
        uni = inv.get("unified_sections") or {}
        lang_trace = prov.get("language_stage_trace") or {}

        lines = [
            f"# TruthLens Verification Report — `{inv['investigation_id']}`",
            "",
            f"- **Report ID:** `{report_data.get('report_id', inv.get('report_id', 'N/A'))}`",
            f"- **Investigation ID:** `{inv['investigation_id']}`",
            f"- **Input Type:** `{inv.get('input_type', 'text')}`",
            f"- **Investigation Date (UTC):** {inv.get('created_at', '')}",
            f"- **Overall Assessment (`[SYSTEM_INFERENCE]`):** `{inv.get('overall_verdict', 'INSUFFICIENT_EVIDENCE')}` ({inv.get('overall_verdict_kn', '')})",
            f"- **Detected Language:** {(inv.get('detected_language') or {}).get('name', 'Unknown')} (`{(inv.get('detected_language') or {}).get('code', 'unknown')}`)",
            f"- **Engine Version:** `{prov.get('engine_version', 'truthlens-evidence-engine-2.3.0')}`",
            f"- **External Search Status:** `{prov.get('external_search_status', 'unknown')}`",
            "",
            "## 1. Original Input (`[USER_INPUT]`)",
            f"> {inv.get('original_input', '')}",
        ]
        if inv.get("source_url"):
            lines.append(f"- **Submitted Source URL (`[USER_INPUT]`):** {inv['source_url']}")

        lines.extend([
            "",
            "## 2. Overall Reasoning & Evidence Sufficiency (`[SYSTEM_INFERENCE]`)",
            f"- **Summary:** {inv.get('reasoning_summary', '')}",
            f"- **Kannada Summary:** {inv.get('reasoning_summary_kn', '')}",
            f"- **Uncertainty Level:** `{(inv.get('uncertainty') or {}).get('level', '')}` — {(inv.get('uncertainty') or {}).get('explanation', '')}",
        ])
        if lang_trace.get("translation_uncertainty_note"):
            lines.append(f"- **Multilingual Note (`[SYSTEM_INFERENCE]`):** {lang_trace['translation_uncertainty_note']}")

        lines.extend(["", "## 3. Extracted Claims & Claim-Level Verdicts"])
        claims = inv.get("claims") or []
        if not claims:
            lines.append("_No checkable factual claims were extracted from the input._")
        for clm in claims:
            suff = clm.get("sufficiency") or {}
            lines.extend([
                f"### Claim #{clm.get('claim_index')}: `{clm.get('verdict')}` (`{clm.get('statement_type')}`)",
                f"- **Text (`[USER_INPUT]`):** {clm.get('original_text') or clm.get('text')}",
                f"- **Language:** `{clm.get('language')}` | **Requires Current Info:** `{clm.get('requires_current_info', False)}`",
                f"- **Sufficiency (`[SYSTEM_INFERENCE]`):** `{suff.get('sufficiency_level', 'unknown')}` (abstained: `{suff.get('abstained', False)}`)",
                f"- **Rationale (`[SYSTEM_INFERENCE]`):** {clm.get('reasoning_summary', '')}",
            ])

        def _format_sources(title: str, items: list, empty_msg: str) -> None:
            lines.extend(["", f"## {title} (`[RETRIEVED_EVIDENCE]`)"])
            if not items:
                lines.append(f"_{empty_msg}_")
                return
            for s in items:
                cv = s.get("citation_verification") or {}
                pub_dt = cv.get("publication_date_display") or s.get("publication_date") or "unknown"
                ret_dt = s.get("retrieval_date") or prov.get("retrieval_timestamp") or "unknown"
                cit_st = cv.get("citation_status", "unverified")
                prov_src = cv.get("excerpt_provenance", "archive")
                nli = s.get("nli_signal") or {}
                nli_tag = f" | `[MODEL_OUTPUT]` NLI: `{nli.get('verdict')}` ({nli.get('confidence')})" if nli.get("available") else ""
                lines.append(
                    f"- **{s.get('publisher')}** (`{s.get('source_category')}`, published: `{pub_dt}`, retrieved: `{ret_dt}`, "
                    f"citation: `{cit_st}` / `{prov_src}`): {s.get('excerpt', '')} — "
                    f"Source: {s.get('source_url') or s.get('document_ref')}{nli_tag}"
                )

        _format_sources("4. Supporting Evidence", inv.get("supporting_sources") or [], "No directly supporting passages retrieved.")
        _format_sources("5. Contradicting Evidence", inv.get("contradicting_sources") or [], "No directly contradicting passages retrieved.")
        _format_sources("6. Contextual & Qualifying Evidence", inv.get("context_sources") or [], "No additional contextual passages retrieved.")

        # Multimodal Forensics & Emotion (when present in Unified Investigations)
        forensics = uni.get("forensic_screening")
        if forensics:
            lines.extend([
                "",
                "## 7. Media Forensic Screening (`[HEURISTIC_SIGNAL]` / `[MODEL_OUTPUT]`)",
                f"- **Screening Verdict (`[HEURISTIC_SIGNAL]`):** `{forensics.get('verdict')}`",
                f"- **Summary:** {forensics.get('summary', '')}",
                f"- **Face Detector (`[MODEL_OUTPUT]`):** `{(forensics.get('model_info') or {}).get('face_detector', 'unknown')}`",
                f"- **Neural Deepfake Classifier Available:** `{(forensics.get('model_info') or {}).get('neural_deepfake_classifier_available', False)}`",
                "- **Mandatory Limitation:** Signal-level forensic screening is NOT a universal deepfake detector and never proves media authenticity.",
            ])

        emo = uni.get("emotion_analysis")
        if emo:
            lines.extend([
                "",
                "## 8. Emotion Estimates (`[HEURISTIC_SIGNAL]` — Decoupled from Factual Truth)",
                f"- **Combined Dominant Tone:** `{(emo.get('combined_tone') or {}).get('dominant_emotion', 'Neutral')}`",
                f"- **Modalities Analyzed:** `{', '.join(emo.get('modalities_analyzed') or [])}`",
                f"- **Disclaimer:** {(emo.get('combined_tone') or {}).get('note', 'Emotion cues do not establish truth or psychological state.')}",
            ])

        lines.extend([
            "",
            "## 9. Limitations & Methodology Summary",
        ])
        for lim in inv.get("limitations") or []:
            lines.append(f"- {lim}")
        lines.extend([
            f"- **Retrieval Methods:** `{', '.join(prov.get('retrieval_methods') or []) or 'none'}`",
            "- **Provenance Key:** `[USER_INPUT]` = submitted text/media; `[RETRIEVED_EVIDENCE]` = unedited source excerpts; `[MODEL_OUTPUT]` = neural model output; `[HEURISTIC_SIGNAL]` = deterministic signal/lexicon screening; `[SYSTEM_INFERENCE]` = multi-signal evidence arbitration.",
        ])

        return "\n".join(lines) + "\n"


report_service = ReportService()
