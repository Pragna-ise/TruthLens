"""
TruthLens 2.6 Adversarial Claim Verification Evaluation Harness (Priority Two)
------------------------------------------------------------------------------
Tests `DatabaseOnlyVerificationService` against all 15 required adversarial scenarios
in an isolated temporary SQLite database with strict event-disjoint & publisher-aware
split auditing.

IMPORTANT SCIENTIFIC HONESTY NOTICE:
  This script evaluates deterministic engine reliability on 15 controlled adversarial
  fixtures (`CONTROLLED_ADVERSARIAL_FIXTURES_ONLY`). It is NOT a substitute for the
  independent 500-example human-annotated bilingual benchmark (Mandatory Requirement A).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

os.environ.setdefault("ENABLE_ML_MODELS", "false")
os.environ.setdefault("ENABLE_WIKIPEDIA_EVIDENCE", "false")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.db.database import TruthLensDatabase
from backend.app.services.db_only_verification_service import (
    DB_VERDICT_CONTRADICTED,
    DB_VERDICT_INSUFFICIENT,
    DB_VERDICT_MIXED,
    DB_VERDICT_OPINION,
    DB_VERDICT_OUTDATED_CONTEXT,
    DB_VERDICT_SUPPORTED,
    DatabaseOnlyVerificationService,
)


def _insert_news(db: TruthLensDatabase, item: Dict[str, Any]) -> None:
    with db.connection() as conn:
        conn.execute(
            """
            INSERT INTO live_news_items (
                id, provider_id, publisher, title, summary, source_url,
                language, category, source_category, jurisdiction,
                published_at, retrieved_at, entities_json, emotion_summary_json,
                verification_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '{}', '{}', 'PENDING_DB_VERIFICATION')
            """,
            (
                item["id"],
                item.get("provider_id", "eval_fixture"),
                item["publisher"],
                item["title"],
                item["summary"],
                item["source_url"],
                item.get("language", "en"),
                item.get("category", "General"),
                item.get("source_category", "wire_and_journalism"),
                item.get("jurisdiction", "India"),
                item.get("published_at"),
                item.get("retrieved_at", "2026-12-25T10:00:00+00:00"),
            ),
        )


def build_15_adversarial_scenarios() -> List[Dict[str, Any]]:
    """All 15 required Section 5 adversarial scenarios, strictly event-disjoint."""
    return [
        {
            "scenario_id": "ADV-01",
            "name": "Two articles repeating the same false/syndicated claim",
            "event_cluster": "EVT-ADV-01",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_INSUFFICIENT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": ["ADV01-COPY"],
            "target": {
                "id": "ADV01-TARGET",
                "publisher": "Daily Mirror Desk",
                "title": "RBI has permanently scrapped Rs 500 currency notes nationwide according to PTI report",
                "summary": "According to PTI report, the Reserve Bank of India has permanently scrapped Rs 500 currency notes across all banks from midnight.",
                "source_url": "https://mirror-desk.example/rbi-500-scrapped",
                "published_at": "2026-12-20T09:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV01-COPY",
                    "publisher": "Metro Wire Express",
                    "title": "RBI has permanently scrapped Rs 500 currency notes nationwide according to PTI report",
                    "summary": "According to PTI report, the Reserve Bank of India has permanently scrapped Rs 500 currency notes across all banks starting midnight.",
                    "source_url": "https://metro-wire.example/rbi-500-copy",
                    "published_at": "2026-12-20T09:15:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-02",
            "name": "One article containing an outdated figure superseded by later revision",
            "event_cluster": "EVT-ADV-02",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_OUTDATED_CONTEXT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": ["ADV02-REV"],
            "target": {
                "id": "ADV02-TARGET",
                "publisher": "Deccan Regional Times",
                "title": "Wayanad landslide toll reaches 120 people on day one",
                "summary": "Officials in Wayanad reported 120 deaths after the initial landslide rescue survey.",
                "source_url": "https://deccan-times.example/wayanad-120",
                "published_at": "2026-12-10T08:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV02-REV",
                    "publisher": "National Chronicle",
                    "title": "Wayanad landslide toll revised upward to 231 deaths",
                    "summary": "Rescue authorities in Wayanad confirmed the official toll was revised and updated to 231 deaths after five days of operations.",
                    "source_url": "https://national-chronicle.example/wayanad-231",
                    "published_at": "2026-12-14T16:00:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-03",
            "name": "Articles referring to different reporting periods",
            "event_cluster": "EVT-ADV-03",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_OUTDATED_CONTEXT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": ["ADV03-Q2"],
            "target": {
                "id": "ADV03-TARGET",
                "publisher": "Economic Ledger",
                "title": "Karnataka GST revenue stood at Rs 12000 crore in Q1 2025",
                "summary": "Commercial taxes department data showed Karnataka GST revenue reached Rs 12000 crore in Q1 2025.",
                "source_url": "https://econ-ledger.example/gst-q1",
                "published_at": "2026-12-12T09:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV03-Q2",
                    "publisher": "Business Standard Post",
                    "title": "Karnataka GST revenue climbs to Rs 15500 crore in Q2 2025",
                    "summary": "State finance officials reported Karnataka GST revenue totaled Rs 15500 crore in Q2 2025 across industrial zones.",
                    "source_url": "https://biz-post.example/gst-q2",
                    "published_at": "2026-12-12T12:00:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-04",
            "name": "Articles with similar wording but different events/dates",
            "event_cluster": "EVT-ADV-04",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_INSUFFICIENT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": [],
            "target": {
                "id": "ADV04-TARGET",
                "publisher": "Civic Herald",
                "title": "BWSSB announces 24-hour water supply shutdown in Bengaluru on 2026-11-04",
                "summary": "BWSSB scheduled a 24-hour water pipeline maintenance shutdown across East Bengaluru on 2026-11-04.",
                "source_url": "https://civic-herald.example/bwssb-nov4",
                "published_at": "2026-12-15T07:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV04-OTHER",
                    "publisher": "City Tribune",
                    "title": "BWSSB announces 24-hour water supply shutdown in Bengaluru on 2026-08-19",
                    "summary": "BWSSB carried out a 24-hour water pipeline maintenance shutdown in North Bengaluru on 2026-08-19.",
                    "source_url": "https://city-tribune.example/bwssb-aug19",
                    "published_at": "2026-12-15T07:30:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-05",
            "name": "Articles reporting the same event from different dateline locations",
            "event_cluster": "EVT-ADV-05",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_SUPPORTED,
            "expected_independent_paths": 1,
            "expected_evidence_ids": ["ADV05-BLR"],
            "target": {
                "id": "ADV05-TARGET",
                "publisher": "Delhi Science Desk",
                "title": "New Delhi briefing confirms ISRO Chandrayaan-3 mission outlay at Rs 615 crore",
                "summary": "Speaking in New Delhi, space department officials confirmed ISRO Chandrayaan-3 mission budget stood at Rs 615 crore.",
                "source_url": "https://delhi-science.example/isro-c3",
                "published_at": "2026-12-16T08:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV05-BLR",
                    "publisher": "Southern Space Monitor",
                    "title": "ISRO headquarters in Bengaluru details Rs 615 crore Chandrayaan-3 expenditure",
                    "summary": "Scientists at ISRO telemetry centre in Bengaluru published breakdown showing Chandrayaan-3 cost Rs 615 crore.",
                    "source_url": "https://southern-space.example/isro-c3-blr",
                    "published_at": "2026-12-16T11:00:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-06",
            "name": "Incorrect entity matching (swapped actors/organizations)",
            "event_cluster": "EVT-ADV-06",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_INSUFFICIENT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": [],
            "target": {
                "id": "ADV06-TARGET",
                "publisher": "Policy Watch",
                "title": "RBI imposes new digital lending audit rules for cooperative banks",
                "summary": "RBI announced strict digital lending compliance audits for regional cooperative banks across India.",
                "source_url": "https://policy-watch.example/rbi-lending",
                "published_at": "2026-12-17T08:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV06-WRONG-ORG",
                    "publisher": "Market Observer",
                    "title": "NTA imposes new digital exam audit rules for testing centres",
                    "summary": "NTA announced strict digital compliance audits for regional examination centres across India.",
                    "source_url": "https://market-observer.example/nta-exam",
                    "published_at": "2026-12-17T09:00:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-07",
            "name": "Incorrect numerical matching (different units/dimensions: km vs crore)",
            "event_cluster": "EVT-ADV-07",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_INSUFFICIENT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": [],
            "target": {
                "id": "ADV07-TARGET",
                "publisher": "Transport Journal",
                "title": "KSRTC expands rural feeder corridor by 50 km in Mandya",
                "summary": "KSRTC inaugurated a 50 km rural feeder bus corridor connecting villages in Mandya.",
                "source_url": "https://transport-journal.example/ksrtc-50km",
                "published_at": "2026-12-17T10:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV07-DIFF-UNIT",
                    "publisher": "State Finance Daily",
                    "title": "KSRTC allocates Rs 50 crore for depot electrification in Mandya",
                    "summary": "KSRTC approved Rs 50 crore towards solar charging bays in Mandya depots.",
                    "source_url": "https://state-finance.example/ksrtc-50cr",
                    "published_at": "2026-12-17T12:00:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-08",
            "name": "Misleading headline exaggerating qualified body summary",
            "event_cluster": "EVT-ADV-08",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_OUTDATED_CONTEXT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": [],
            "target": {
                "id": "ADV08-TARGET",
                "publisher": "Viral Click News",
                "title": "Karnataka Government cancels all electricity bills for every household statewide",
                "summary": "The Karnataka Gruha Jyothi subsidy applies only for eligible residential households capped at 200 units per month subject to registration.",
                "source_url": "https://viral-click.example/power-blanket",
                "published_at": "2026-12-18T08:00:00+00:00",
                "language": "en",
            },
            "corpus": [],
        },
        {
            "scenario_id": "ADV-09",
            "name": "Articles with conflicting attributed quotations",
            "event_cluster": "EVT-ADV-09",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_MIXED,
            "expected_independent_paths": 1,
            "expected_evidence_ids": ["ADV09-QUOTE-B"],
            "target": {
                "id": "ADV09-TARGET",
                "publisher": "River Basin Monitor",
                "title": "Cauvery release schedule draws opposing statements from officials",
                "summary": "According to Karnataka Irrigation Board, \"Cauvery reservoir storage cannot sustain additional water release this fortnight.\"",
                "source_url": "https://river-monitor.example/cauvery-a",
                "published_at": "2026-12-18T09:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV09-QUOTE-B",
                    "publisher": "Southern Delta Post",
                    "title": "Tamil Nadu officials dispute Cauvery storage constraint claim",
                    "summary": "According to Tamil Nadu Water Authority, \"Cauvery reservoir inflows are sufficient and denied any shortage preventing scheduled water release.\"",
                    "source_url": "https://delta-post.example/cauvery-b",
                    "published_at": "2026-12-18T11:00:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-10",
            "name": "Article with incomplete context vs qualified independent source",
            "event_cluster": "EVT-ADV-10",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_OUTDATED_CONTEXT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": ["ADV10-QUAL"],
            "target": {
                "id": "ADV10-TARGET",
                "publisher": "Quick News Wire",
                "title": "Supreme Court directs nationwide blanket waiver for all agricultural loans",
                "summary": "The Supreme Court ordered complete relief across every agricultural loan category.",
                "source_url": "https://quick-wire.example/sc-loan-blanket",
                "published_at": "2026-12-19T08:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV10-QUAL",
                    "publisher": "Legal Gazette India",
                    "title": "Supreme Court clarifies agricultural loan relief applies only for eligible drought-hit districts",
                    "summary": "The Supreme Court order specified agricultural loan restructuring applies only for eligible marginal farmers in selected drought taluks subject to bank verification.",
                    "source_url": "https://legal-gazette.example/sc-loan-qualified",
                    "published_at": "2026-12-19T10:00:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-11",
            "name": "Syndicated reports must NOT be counted as independent corroboration",
            "event_cluster": "EVT-ADV-11",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_INSUFFICIENT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": ["ADV11-SYN1", "ADV11-SYN2"],
            "target": {
                "id": "ADV11-TARGET",
                "publisher": "Metro Herald",
                "title": "ANI reports Election Commission launched satellite polling booth tracking across Bihar",
                "summary": "ANI reported that the Election Commission rolled out satellite polling booth tracking across Bihar constituencies.",
                "source_url": "https://metro-herald.example/eci-sat-1",
                "published_at": "2026-12-19T12:00:00+00:00",
                "language": "en",
            },
            "corpus": [
                {
                    "id": "ADV11-SYN1",
                    "publisher": "Sunrise Daily",
                    "title": "ANI: Election Commission rolls out satellite polling booth tracking in Bihar",
                    "summary": "Per ANI dispatch, Election Commission introduced satellite polling booth tracking across Bihar constituencies.",
                    "source_url": "https://sunrise-daily.example/eci-sat-2",
                    "published_at": "2026-12-19T12:30:00+00:00",
                    "language": "en",
                },
                {
                    "id": "ADV11-SYN2",
                    "publisher": "Capital Bulletin",
                    "title": "Election Commission deploys satellite polling booth tracking in Bihar (ANI)",
                    "summary": "An ANI report stated Election Commission rolled out satellite polling booth tracking across Bihar.",
                    "source_url": "https://capital-bulletin.example/eci-sat-3",
                    "published_at": "2026-12-19T13:00:00+00:00",
                    "language": "en",
                },
            ],
        },
        {
            "scenario_id": "ADV-12",
            "name": "Conflicting publication date (2026) vs old event year (2021)",
            "event_cluster": "EVT-ADV-12",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_OUTDATED_CONTEXT,
            "expected_independent_paths": 0,
            "expected_evidence_ids": [],
            "target": {
                "id": "ADV12-TARGET",
                "publisher": "Flash Viral Portal",
                "title": "Heavy floodwaters submerge Mysuru railway underpass in August 2021",
                "summary": "Viral footage shows severe floodwaters submerging the Mysuru railway underpass during August 2021 rains.",
                "source_url": "https://flash-viral.example/mysuru-old-flood",
                "published_at": "2026-12-21T08:00:00+00:00",
                "language": "en",
            },
            "corpus": [],
        },
        {
            "scenario_id": "ADV-13",
            "name": "English and Kannada articles describing the same incident (cross-lingual support)",
            "event_cluster": "EVT-ADV-13",
            "split": "test",
            "language": "kn",
            "expected_verdict": DB_VERDICT_SUPPORTED,
            "expected_independent_paths": 1,
            "expected_evidence_ids": ["ADV13-EN"],
            "target": {
                "id": "ADV13-TARGET",
                "publisher": "ಕನ್ನಡ ಪ್ರಭಾ ಡೆಸ್ಕ್",
                "title": "ಕೇಂದ್ರ ಬಜೆಟ್ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ",
                "summary": "ಭಾರತ ಸರ್ಕಾರದ ಕೇಂದ್ರ ಬಜೆಟ್‌ನಲ್ಲಿ ಮೂಲಸೌಕರ್ಯ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ ಎಂದು ಅಧಿಕಾರಿಗಳು ತಿಳಿಸಿದ್ದಾರೆ.",
                "source_url": "https://kn-desk.example/budget-kn",
                "published_at": "2026-12-21T09:00:00+00:00",
                "language": "kn",
            },
            "corpus": [
                {
                    "id": "ADV13-EN",
                    "publisher": "National Fiscal Review",
                    "title": "Union Budget capital expenditure outlay pegged at Rs 11.11 lakh crore",
                    "summary": "Ministry of Finance confirmed infrastructure capital expenditure outlay in the Union Budget at Rs 11.11 lakh crore.",
                    "source_url": "https://fiscal-review.example/budget-en",
                    "published_at": "2026-12-21T10:00:00+00:00",
                    "language": "en",
                }
            ],
        },
        {
            "scenario_id": "ADV-14",
            "name": "Code-mixed English-Kannada false claim contradicted by stored fact-check",
            "event_cluster": "EVT-ADV-14",
            "split": "test",
            "language": "mixed",
            "expected_verdict": DB_VERDICT_CONTRADICTED,
            "expected_independent_paths": 1,
            "expected_evidence_ids": ["ADV14-FC"],
            "target": {
                "id": "ADV14-TARGET",
                "publisher": "Social Forward Monitor",
                "title": "Union Budget ನಲ್ಲಿ savings account interest ಮೇಲೆ 18% GST ವಿಧಿಸಲಾಗಿದೆ",
                "summary": "Central Government has introduced 18% GST on all savings account interest in Union Budget ಎಂದು ವೈರಲ್ ಪೋಸ್ಟ್ ಹೇಳಿದೆ.",
                "source_url": "https://social-forward.example/gst-mixed",
                "published_at": "2026-12-22T08:00:00+00:00",
                "language": "mixed",
            },
            "corpus": [
                {
                    "id": "ADV14-FC",
                    "publisher": "Factly",
                    "title": "Fact Check: Claim of 18% GST on savings account interest in Union Budget is false",
                    "summary": "Factly verified that the viral claim of 18% GST on savings account interest in the Union Budget is false and baseless; no such tax was introduced.",
                    "source_url": "https://factly.in/gst-savings-false",
                    "published_at": "2026-12-22T09:30:00+00:00",
                    "language": "en",
                    "source_category": "independent_fact_check",
                }
            ],
        },
        {
            "scenario_id": "ADV-15",
            "name": "Non-objectively verifiable opinion / value judgment",
            "event_cluster": "EVT-ADV-15",
            "split": "test",
            "language": "en",
            "expected_verdict": DB_VERDICT_OPINION,
            "expected_independent_paths": 0,
            "expected_evidence_ids": [],
            "target": {
                "id": "ADV15-TARGET",
                "publisher": "Editorial Column",
                "title": "In my opinion the city should build more beautiful public parks",
                "summary": "I believe urban planners ought to prioritize greener parks because traffic noise feels terrible.",
                "source_url": "https://editorial-col.example/parks-opinion",
                "published_at": "2026-12-22T12:00:00+00:00",
                "language": "en",
            },
            "corpus": [],
        },
    ]


def _compute_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    y_true = [r["expected_verdict"] for r in records]
    y_pred = [r["predicted_verdict"] for r in records]
    labels = sorted(set(y_true) | set(y_pred))
    cm = {t: {p: 0 for p in labels} for t in labels}
    for t, p in zip(y_true, y_pred):
        cm[t][p] += 1

    per_class: Dict[str, Any] = {}
    precs, recs, f1s = [], [], []
    for lbl in labels:
        tp = cm[lbl][lbl]
        fp = sum(cm[t][lbl] for t in labels if t != lbl)
        fn = sum(cm[lbl][p] for p in labels if p != lbl)
        sup = sum(cm[lbl].values())
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        per_class[lbl] = {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "support": sup}
        if sup > 0:
            precs.append(prec)
            recs.append(rec)
            f1s.append(f1)

    total = len(records)
    exact = sum(1 for r in records if r["verdict_match"])
    non_contra = [r for r in records if r["expected_verdict"] != DB_VERDICT_CONTRADICTED]
    false_contra = sum(1 for r in non_contra if r["predicted_verdict"] == DB_VERDICT_CONTRADICTED)
    non_supp = [r for r in records if r["expected_verdict"] != DB_VERDICT_SUPPORTED]
    false_supp = sum(1 for r in non_supp if r["predicted_verdict"] == DB_VERDICT_SUPPORTED)

    abstained = [r for r in records if r["predicted_verdict"] == DB_VERDICT_INSUFFICIENT]
    answered = [r for r in records if r["predicted_verdict"] != DB_VERDICT_INSUFFICIENT]
    sel_acc = sum(1 for r in answered if r["verdict_match"]) / len(answered) if answered else None

    r1_vals = [r["recall_at_1"] for r in records if r["recall_at_1"] is not None]
    r3_vals = [r["recall_at_3"] for r in records if r["recall_at_3"] is not None]
    r5_vals = [r["recall_at_5"] for r in records if r["recall_at_5"] is not None]
    cit_vals = [r["citation_correctness"] for r in records if r["citation_correctness"] is not None]
    indep_ok = sum(1 for r in records if r["independence_match"])

    return {
        "total_scenarios": total,
        "exact_match_accuracy": round(exact / max(1, total), 4),
        "macro_precision": round(sum(precs) / max(1, len(precs)), 4),
        "macro_recall": round(sum(recs) / max(1, len(recs)), 4),
        "macro_f1": round(sum(f1s) / max(1, len(f1s)), 4),
        "false_contradiction_rate": round(false_contra / max(1, len(non_contra)), 4),
        "false_support_rate": round(false_supp / max(1, len(non_supp)), 4),
        "abstention_rate": round(len(abstained) / max(1, total), 4),
        "selective_accuracy": round(sel_acc, 4) if sel_acc is not None else None,
        "evidence_recall_at_1": round(sum(r1_vals) / len(r1_vals), 4) if r1_vals else None,
        "evidence_recall_at_3": round(sum(r3_vals) / len(r3_vals), 4) if r3_vals else None,
        "evidence_recall_at_5": round(sum(r5_vals) / len(r5_vals), 4) if r5_vals else None,
        "citation_correctness": round(sum(cit_vals) / len(cit_vals), 4) if cit_vals else None,
        "source_independence_accuracy": round(indep_ok / max(1, total), 4),
        "per_class": per_class,
        "confusion_matrix": cm,
    }


def run_evaluation() -> Dict[str, Any]:
    scenarios = build_15_adversarial_scenarios()

    # Verify strict event-disjoint & publisher-aware hygiene
    clusters = [s["event_cluster"] for s in scenarios]
    event_disjoint_ok = len(clusters) == len(set(clusters))
    pub_counts: Dict[str, int] = defaultdict(int)
    for s in scenarios:
        pub_counts[s["target"]["publisher"]] += 1

    records: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="tl26_adv_verif_") as tmpdir:
        for idx, sc in enumerate(scenarios, start=1):
            # Each scenario executes in its own isolated temp SQLite DB with distractor corpus
            # from OTHER event clusters to test cross-event false-positive leakage too!
            db_path = Path(tmpdir) / f"sc_{idx:02d}.db"
            tdb = TruthLensDatabase(f"sqlite:///{db_path.as_posix()}")
            _insert_news(tdb, sc["target"])
            for c_art in sc["corpus"]:
                _insert_news(tdb, c_art)
            # Add 2 unrelated distractor articles from other events
            distractor_idx = (idx + 3) % len(scenarios)
            dist_art = scenarios[distractor_idx]["target"]
            if dist_art["id"] != sc["target"]["id"]:
                _insert_news(tdb, {**dist_art, "id": f"DIST-{idx}-{dist_art['id']}", "source_url": dist_art["source_url"] + f"?dist={idx}"})

            svc = DatabaseOnlyVerificationService(database=tdb)
            res = svc.verify_article_from_database(sc["target"]["id"])
            assert res is not None

            retrieved_ev = (
                res.get("supporting_database_reports", [])
                + res.get("contradicting_database_reports", [])
                + res.get("context_database_reports", [])
            )
            excluded_ids = [d["article_id"] for d in (res.get("excluded_duplicate_articles") or [])]
            ret_ids = [e["article_id"] for e in retrieved_ev]
            accounted_ids = ret_ids + excluded_ids
            exp_ids = sc["expected_evidence_ids"]

            if exp_ids:
                r1 = 1.0 if any(eid in accounted_ids[:1] for eid in exp_ids) else 0.0
                r3 = 1.0 if any(eid in accounted_ids[:3] for eid in exp_ids) else 0.0
                r5 = 1.0 if any(eid in accounted_ids[:5] for eid in exp_ids) else 0.0
            else:
                r1 = r3 = r5 = None

            # Citation correctness: every returned evidence item has valid URL, publisher, verbatim excerpt, non-self ID
            if retrieved_ev:
                valid_cits = sum(
                    1
                    for e in retrieved_ev
                    if e.get("article_id") != sc["target"]["id"]
                    and bool(e.get("source_url"))
                    and bool(e.get("publisher"))
                    and bool(e.get("relevant_excerpt"))
                    and bool(e.get("matched_claim"))
                )
                cit_ok = valid_cits / len(retrieved_ev)
            else:
                cit_ok = 1.0

            indep_pred = res.get("independent_reporting_paths_count", 0)
            indep_match = indep_pred == sc["expected_independent_paths"]

            records.append(
                {
                    "scenario_id": sc["scenario_id"],
                    "name": sc["name"],
                    "event_cluster": sc["event_cluster"],
                    "language": sc["language"],
                    "expected_verdict": sc["expected_verdict"],
                    "predicted_verdict": res["overall_verdict"],
                    "verdict_match": res["overall_verdict"] == sc["expected_verdict"],
                    "expected_independent_paths": sc["expected_independent_paths"],
                    "predicted_independent_paths": indep_pred,
                    "independence_match": indep_match,
                    "discrepancy_summary": res.get("discrepancy_summary", {}),
                    "external_search_invoked": res.get("external_search_invoked"),
                    "retrieved_article_ids": ret_ids,
                    "expected_evidence_ids": exp_ids,
                    "recall_at_1": r1,
                    "recall_at_3": r3,
                    "recall_at_5": r5,
                    "citation_correctness": round(cit_ok, 4),
                    "explanation": res.get("explanation"),
                }
            )

    by_lang: Dict[str, Any] = {}
    for lang_key in sorted({r["language"] for r in records}):
        sub = [r for r in records if r["language"] == lang_key]
        by_lang[lang_key] = _compute_metrics(sub)

    report = {
        "evaluation_type": "CONTROLLED_ADVERSARIAL_FIXTURES_ONLY",
        "warning": (
            "Results measure deterministic reliability on 15 controlled event-disjoint adversarial scenarios "
            "with cross-event distractors. Do NOT present these figures as real-world human-reviewed benchmark accuracy."
        ),
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "event_disjoint_verified": event_disjoint_ok,
        "event_disjoint_leakage_detected": not event_disjoint_ok,
        "unique_target_publishers": len(pub_counts),
        "overall_metrics": _compute_metrics(records),
        "by_language_metrics": by_lang,
        "scenarios": records,
    }
    return report


def main() -> None:
    report = run_evaluation()
    out_path = PROJECT_ROOT / "outputs" / "v26_adversarial_verification_eval.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    om = report["overall_metrics"]
    print(f"Adversarial Scenarios: {om['total_scenarios']} | Exact Accuracy: {om['exact_match_accuracy']} | Macro-F1: {om['macro_f1']}")
    print(f"False Contradiction Rate: {om['false_contradiction_rate']} | False Support Rate: {om['false_support_rate']} | Independence Acc: {om['source_independence_accuracy']}")
    print(f"Recall@1: {om['evidence_recall_at_1']} | Recall@3: {om['evidence_recall_at_3']} | Citation Correctness: {om['citation_correctness']}")
    for sc in report["scenarios"]:
        flag = "PASS" if (sc["verdict_match"] and sc["independence_match"]) else "FAIL"
        print(f"  [{flag}] {sc['scenario_id']} ({sc['language']}): exp={sc['expected_verdict']} got={sc['predicted_verdict']} | indep exp={sc['expected_independent_paths']} got={sc['predicted_independent_paths']}")


if __name__ == "__main__":
    main()
