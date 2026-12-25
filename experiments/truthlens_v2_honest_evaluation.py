"""
TruthLens 2.0 Genuine, Leak-Free Research Evaluation Suite (Part 13)
--------------------------------------------------------------------
Audits and evaluates ONLY real datasets present in `data/` without:
  - Train/test claim duplication leakage
  - Artificial validation Gaussian noise
  - Hardcoded / simulated metrics (`corpus_480`, simulated human annotators)

Runs 3 cleanly separated evaluations:
  1. Internal Development Dataset Audit & Leak-Free Event-Disjoint CV on
     `data/labeled/claim_verification_pairs.csv` (66 rows -> deduplicated to 22 unique EN claims).
  2. Bilingual Framing Evaluation (`data/labeled/framing_labels.csv`, 72 clips: 40 EN / 32 KN),
     reporting English and Kannada metrics SEPARATELY.
  3. Controlled Bilingual End-to-End Verification Fixture (EN + KN, clearly labeled as
     internal controlled fixture, NEVER claimed as external human validation), measuring
     Recall@1, Recall@3, MRR, abstention coverage, selective accuracy, and latency.
"""

from __future__ import annotations

import csv
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.evidence_retrieval_service import evidence_retrieval_service
from backend.app.services.verification_service import verification_service

DATA_DIR = PROJECT_ROOT / "data"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)


def evaluate_claim_pairs_leak_free() -> Dict[str, Any]:
    """
    Deduplicates `claim_verification_pairs.csv` (66 rows -> 22 unique EN claims)
    and runs genuine event-disjoint GroupKFold evaluation without annotator-explanation leakage.
    """
    path = DATA_DIR / "labeled" / "claim_verification_pairs.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))

    # Audit provenance & duplication
    lang_counts = dict(Counter(r["language"] for r in rows))
    kn_script_rows = sum(1 for r in rows if any("\u0C80" <= c <= "\u0CFF" for c in r["extracted_claim"]))

    # Deduplicate by exact extracted_claim text so no claim appears in both train and test
    unique_map: Dict[str, Dict[str, str]] = {}
    for r in rows:
        key = r["extracted_claim"].strip()
        if key not in unique_map:
            unique_map[key] = r
    unique_rows = list(unique_map.values())

    label_counts_raw = dict(Counter(r["label"].lower() for r in rows))
    label_counts_dedup = dict(Counter(r["label"].lower() for r in unique_rows))
    events = [r["event"] for r in unique_rows]
    unique_events = sorted(set(events))

    # Event-disjoint GroupKFold on deduplicated claims ONLY (text = extracted_claim only, no verdict explanation leakage!)
    X = [r["extracted_claim"] for r in unique_rows]
    y = np.array([r["label"].lower() for r in unique_rows])
    groups = np.array(events)
    classes = ["supported", "contradicted", "unverifiable"]

    n_splits = min(5, len(unique_events))
    gkf = GroupKFold(n_splits=n_splits)
    oof_preds = np.empty(len(y), dtype=object)

    for tr_idx, va_idx in gkf.split(X, y, groups):
        pipe = Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=1.0)),
            ]
        )
        pipe.fit([X[i] for i in tr_idx], y[tr_idx])
        oof_preds[va_idx] = pipe.predict([X[i] for i in va_idx])

    acc = float(accuracy_score(y, oof_preds))
    macro_f1 = float(f1_score(y, oof_preds, labels=classes, average="macro", zero_division=0))
    macro_prec = float(precision_score(y, oof_preds, labels=classes, average="macro", zero_division=0))
    macro_rec = float(recall_score(y, oof_preds, labels=classes, average="macro", zero_division=0))
    per_class_f1 = {
        c: round(float(f1_score(y == c, oof_preds == c, zero_division=0)), 4)
        for c in classes
    }
    cm = confusion_matrix(y, oof_preds, labels=classes).tolist()

    return {
        "evaluation_category": "internal_development_dataset_audit",
        "dataset_path": "data/labeled/claim_verification_pairs.csv",
        "raw_row_count": len(rows),
        "deduplicated_unique_claims": len(unique_rows),
        "duplication_factor": round(len(rows) / max(1, len(unique_rows)), 2),
        "language_column_counts": lang_counts,
        "rows_with_kannada_script": kn_script_rows,
        "label_distribution_raw": label_counts_raw,
        "label_distribution_deduplicated": label_counts_dedup,
        "unique_events_count": len(unique_events),
        "protocol": f"{n_splits}-Fold Event-Disjoint GroupKFold on deduplicated claims (zero claim/event overlap; annotator explanation excluded)",
        "baseline_model": "TF-IDF (1,2-gram) + Class-Balanced Logistic Regression",
        "metrics": {
            "accuracy": round(acc, 4),
            "macro_precision": round(macro_prec, 4),
            "macro_recall": round(macro_rec, 4),
            "macro_f1": round(macro_f1, 4),
            "per_class_f1": per_class_f1,
            "confusion_matrix_labels": classes,
            "confusion_matrix": cm,
        },
        "integrity_note": (
            "Severe sample scarcity (only 22 unique English claims, 2 unverifiable) and 0 Kannada claims "
            "make this file unsuitable as a standalone general-purpose verification benchmark; "
            "previously reported 100% / 92.42% scores resulted from 3x duplicate leakage and explanation leakage."
        ),
    }


def evaluate_framing_by_language() -> Dict[str, Any]:
    """
    Evaluates `data/labeled/framing_labels.csv` (72 clips: 40 EN / 32 KN) using transcript +
    problem_definition text, reporting English and Kannada separately.
    """
    path = DATA_DIR / "labeled" / "framing_labels.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    langs = dict(Counter(r["language"].lower() for r in rows))

    # Build text inputs from real transcripts when available, else framing text
    texts: List[str] = []
    for r in rows:
        cid = r["clip_id"]
        lang = r["language"].lower()
        t_text = ""
        for candidate in (
            DATA_DIR / "transcripts" / lang / f"{cid}.json",
            DATA_DIR / "transcripts" / f"{cid}.json",
        ):
            if candidate.exists():
                try:
                    t_text = json.loads(candidate.read_text(encoding="utf-8")).get("full_text", "")
                except Exception:
                    pass
                break
        texts.append(t_text if t_text.strip() else f"{r.get('problem_definition', '')} {r.get('causal_attribution', '')}")

    y_event = np.array([r["event"] for r in rows])
    lang_arr = np.array([r["language"].lower() for r in rows])

    # Stratified 4-fold CV (min event count is 4)
    skf = StratifiedKFold(n_splits=4, shuffle=True, random_state=42)
    oof = np.empty(len(rows), dtype=object)
    for tr_idx, va_idx in skf.split(texts, y_event):
        pipe = Pipeline(
            [
                ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=8000, sublinear_tf=True)),
                ("clf", LogisticRegression(max_iter=1000, C=2.0)),
            ]
        )
        pipe.fit([texts[i] for i in tr_idx], y_event[tr_idx])
        oof[va_idx] = pipe.predict([texts[i] for i in va_idx])

    def _subset_metrics(mask: np.ndarray) -> Dict[str, Any]:
        yt, yp = y_event[mask], oof[mask]
        return {
            "sample_size": int(mask.sum()),
            "accuracy": round(float(accuracy_score(yt, yp)), 4),
            "macro_f1": round(float(f1_score(yt, yp, average="macro", zero_division=0)), 4),
            "weighted_f1": round(float(f1_score(yt, yp, average="weighted", zero_division=0)), 4),
        }

    return {
        "evaluation_category": "internal_bilingual_framing_evaluation",
        "dataset_path": "data/labeled/framing_labels.csv",
        "total_clips": len(rows),
        "language_split": langs,
        "task": "Event Classification (10 classes) from real clip transcripts",
        "protocol": "4-Fold Stratified CV (char_wb 3-5gram TF-IDF + LogisticRegression)",
        "overall": _subset_metrics(np.ones(len(rows), dtype=bool)),
        "english_only": _subset_metrics(lang_arr == "en"),
        "kannada_only": _subset_metrics(lang_arr == "kn"),
    }


def evaluate_truthlens_v2_end_to_end() -> Dict[str, Any]:
    """
    Controlled internal evaluation fixture (EN + KN) testing TruthLens 2.0 end-to-end:
    retrieval Recall@1/3/5, MRR, abstention coverage, selective accuracy, and latency.
    Clearly labeled as internal controlled evaluation — NOT external validation.
    """
    fixtures = [
        # English verifiable & abstention cases
        {
            "id": "EN-01", "lang": "en",
            "claim": "The Central Government introduced an 18% GST on all savings account interest and retirement pensions in Union Budget.",
            "expected_verdict": "CONTRADICTED", "expected_doc_prefix": "PIB-FC-2024-001",
        },
        {
            "id": "EN-02", "lang": "en",
            "claim": "Finance Minister presented Union Budget 2024-25 with capital expenditure outlay pegged at Rs 11.11 lakh crore.",
            "expected_verdict": "SUPPORTED", "expected_doc_prefix": "WIRE-PTI-2024-001",
        },
        {
            "id": "EN-03", "lang": "en",
            "claim": "Video of water overflowing in KRS dam in Mandya proves Karnataka dams are full and government refuses water to Bengaluru.",
            "expected_verdict": "CONTRADICTED", "expected_doc_prefix": "BOOM-2024-089",
        },
        {
            "id": "EN-04", "lang": "en",
            "claim": "Full NEET UG question paper was circulating on dark web forums 3 days before exam date.",
            "expected_verdict": "CONTRADICTED", "expected_doc_prefix": "CR-2024-001",
        },
        {
            "id": "EN-05", "lang": "en",
            "claim": "I think the Union Budget is the worst and most unfair policy ever written.",
            "expected_verdict": "OPINION_OR_NON_FACTUAL", "expected_doc_prefix": None,
        },
        {
            "id": "EN-06", "lang": "en",
            "claim": "Satire: Parliament unanimously replaces Mondays with mandatory nap days.",
            "expected_verdict": "SATIRE_OR_PARODY", "expected_doc_prefix": None,
        },
        {
            "id": "EN-07", "lang": "en",
            "claim": "Archaeologists discovered a functioning bronze Wi-Fi router inside a glacier in Antarctica in 2026.",
            "expected_verdict": "INSUFFICIENT_EVIDENCE", "expected_doc_prefix": None,
        },
        {
            "id": "EN-08", "lang": "en",
            "claim": "A private asteroid mining company launched a passenger train to Saturn last Tuesday.",
            "expected_verdict": "INSUFFICIENT_EVIDENCE", "expected_doc_prefix": None,
        },
        # Kannada verifiable & abstention cases
        {
            "id": "KN-01", "lang": "kn",
            "claim": "ಕೇಂದ್ರ ಬಜೆಟ್‌ನಲ್ಲಿ ಎಲ್ಲಾ ಉಳಿತಾಯ ಖಾತೆ ಬಡ್ಡಿ ಮತ್ತು ಪಿಂಚಣಿ ಮೇಲೆ 18% ಜಿಎಸ್‌ಟಿ ವಿಧಿಸಲಾಗಿದೆ.",
            "expected_verdict": "CONTRADICTED", "expected_doc_prefix": "PIB-FC-2024-001",
        },
        {
            "id": "KN-02", "lang": "kn",
            "claim": "ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.",
            "expected_verdict": "SUPPORTED", "expected_doc_prefix": "WIRE-PTI-2024-001",
        },
        {
            "id": "KN-03", "lang": "kn",
            "claim": "ಮಂಡ್ಯದ ಕೆಆರ್‌ಎಸ್ ಅಣೆಕಟ್ಟು ತುಂಬಿ ಹರಿಯುತ್ತಿದ್ದರೂ ಬೆಂಗಳೂರಿಗೆ ನೀರು ಕೊಡುತ್ತಿಲ್ಲ ಎಂಬ ವಿಡಿಯೋ ವೈರಲ್ ಆಗಿದೆ.",
            "expected_verdict": "CONTRADICTED", "expected_doc_prefix": "BOOM-2024-089",
        },
        {
            "id": "KN-04", "lang": "kn",
            "claim": "ಮಂಗಳ ಗ್ರಹದಲ್ಲಿ ಹಸಿರು ಬಣ್ಣದ ಹಾರುವ ರೈಲು 2026 ರಲ್ಲಿ ಉದ್ಘಾಟನೆಯಾಯಿತು.",
            "expected_verdict": "INSUFFICIENT_EVIDENCE", "expected_doc_prefix": None,
        },
    ]

    details = []
    latencies_ms = []

    for fx in fixtures:
        t0 = time.perf_counter()
        res = verification_service.verify_text(fx["claim"], language_hint=fx["lang"])
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        # Retrieval rank check (only for cases with an expected corpus document)
        rank_hit = None
        if fx["expected_doc_prefix"]:
            ret = evidence_retrieval_service.retrieve_candidates(fx["claim"], top_k=10, use_dense=False)
            for idx, cand in enumerate(ret["candidates"], start=1):
                if cand["passage_id"] == fx["expected_doc_prefix"]:
                    rank_hit = idx
                    break

        details.append(
            {
                "id": fx["id"],
                "lang": fx["lang"],
                "expected_verdict": fx["expected_verdict"],
                "predicted_verdict": res["overall_verdict"],
                "verdict_match": res["overall_verdict"] == fx["expected_verdict"],
                "abstained": res["overall_verdict"] == "INSUFFICIENT_EVIDENCE",
                "expected_doc_prefix": fx["expected_doc_prefix"],
                "retrieval_rank": rank_hit,
                "latency_ms": round(elapsed_ms, 2),
            }
        )

    def _agg(sub: List[Dict[str, Any]]) -> Dict[str, Any]:
        total = len(sub)
        correct = sum(1 for d in sub if d["verdict_match"])
        ret_items = [d for d in sub if d["expected_doc_prefix"]]
        r1 = sum(1 for d in ret_items if d["retrieval_rank"] == 1) / max(1, len(ret_items))
        r3 = sum(1 for d in ret_items if d["retrieval_rank"] is not None and d["retrieval_rank"] <= 3) / max(1, len(ret_items))
        r5 = sum(1 for d in ret_items if d["retrieval_rank"] is not None and d["retrieval_rank"] <= 5) / max(1, len(ret_items))
        mrr = sum((1.0 / d["retrieval_rank"]) if d["retrieval_rank"] else 0.0 for d in ret_items) / max(1, len(ret_items))

        non_abstained = [d for d in sub if not d["abstained"]]
        selective_acc = sum(1 for d in non_abstained if d["verdict_match"]) / max(1, len(non_abstained))
        abstention_cases = [d for d in sub if d["expected_verdict"] == "INSUFFICIENT_EVIDENCE"]
        abstention_recall = sum(1 for d in abstention_cases if d["abstained"]) / max(1, len(abstention_cases))

        return {
            "total_cases": total,
            "end_to_end_accuracy": round(correct / max(1, total), 4),
            "selective_accuracy_non_abstained": round(selective_acc, 4),
            "abstention_coverage": round(sum(1 for d in sub if d["abstained"]) / max(1, total), 4),
            "abstention_recall_on_uncorroborated": round(abstention_recall, 4),
            "retrieval_recall_at_1": round(r1, 4),
            "retrieval_recall_at_3": round(r3, 4),
            "retrieval_recall_at_5": round(r5, 4),
            "retrieval_mrr": round(mrr, 4),
            "mean_latency_ms": round(float(np.mean([d["latency_ms"] for d in sub])), 2),
        }

    return {
        "evaluation_category": "internal_controlled_bilingual_evaluation_fixture",
        "disclaimer": "Controlled internal fixture over the verified local corpus; NOT external real-world validation.",
        "overall": _agg(details),
        "english_only": _agg([d for d in details if d["lang"] == "en"]),
        "kannada_only": _agg([d for d in details if d["lang"] == "kn"]),
        "cases": details,
    }


def main():
    report = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "corpus_480_status": {
            "exists_in_repository": False,
            "finding": "No 480-pair dataset exists in the archive; previous metrics in comprehensive_benchmarks.json were hardcoded Python dictionary literals.",
        },
        "claim_pairs_leak_free_audit": evaluate_claim_pairs_leak_free(),
        "bilingual_framing_evaluation": evaluate_framing_by_language(),
        "truthlens_v2_controlled_bilingual_eval": evaluate_truthlens_v2_end_to_end(),
    }
    out_path = OUTPUTS_DIR / "honest_v2_evaluation.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote honest evaluation report to:", out_path)
    print(json.dumps(
        {
            "claim_pairs_leak_free": report["claim_pairs_leak_free_audit"]["metrics"],
            "framing_en": report["bilingual_framing_evaluation"]["english_only"],
            "framing_kn": report["bilingual_framing_evaluation"]["kannada_only"],
            "v2_e2e_en": report["truthlens_v2_controlled_bilingual_eval"]["english_only"],
            "v2_e2e_kn": report["truthlens_v2_controlled_bilingual_eval"]["kannada_only"],
        },
        indent=2,
    ))


if __name__ == "__main__":
    main()
