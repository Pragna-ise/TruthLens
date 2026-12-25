"""
TruthLens 2.0 System Status, Corpus Telemetry & Methodology Endpoints
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends

from ....core.config import settings
from ....db.database import db
from ....services.audio_analysis_service import audio_analysis_service
from ....services.deepfake_service import deepfake_service
from ....services.evidence_retrieval_service import evidence_retrieval_service
from ....services.history_service import history_service
from ....services.image_analysis_service import image_analysis_service
from ....services.inference_service import inference_service
from ....services.live_event_bus import live_event_bus
from ....services.live_ingestion_scheduler import live_ingestion_scheduler
from ....services.live_news_service import live_news_service
from ....services.malware_scanner_service import malware_scanner_service
from ....services.multilingual_service import VERDICT_LABELS_KN, multilingual_service
from ....services.source_diversity_service import source_diversity_service
from ....services.source_validation_service import SOURCE_CATEGORY_SPECS
from ....services.video_analysis_service import video_analysis_service
from ....workers.celery_app import get_worker_queue_status
from .auth import get_optional_current_user

router = APIRouter()


@router.get("/status", summary="Comprehensive real-time health of DB, RSS feeds, background queue, SSE stream, and ML models")
def system_status() -> Dict[str, Any]:
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "database": db.health_check(),
        "evidence_corpus": evidence_retrieval_service.get_corpus_stats(),
        "ml_models": inference_service.get_health_report(),
        "multimodal_capabilities": {
            "image": image_analysis_service.get_capabilities(),
            "audio": audio_analysis_service.get_capabilities(),
            "video": video_analysis_service.get_capabilities(),
            "deepfake": deepfake_service.get_capabilities(),
        },
        "live_news_providers": live_news_service.get_provider_status(),
        "background_scheduler": live_ingestion_scheduler.get_status(),
        "live_notifications": live_event_bus.get_status(),
        "processing_queue": live_news_service.get_processing_counts(),
        "malware_scanner": malware_scanner_service.get_scanner_status(),
        "source_diversity_summary": source_diversity_service.evaluate_diversity(max_articles=500)["feed_summary"],
        "worker_queue": get_worker_queue_status(),
        "kannada_support": multilingual_service.get_asr_status(),
        "external_providers": settings.external_provider_status(),
        "persisted_stats": history_service.get_summary_stats(),
    }


@router.get("/operations", summary="Operational diagnostics: dead-letter queue, retryable failures, benchmark & optional-model readiness")
def system_operations_diagnostics() -> Dict[str, Any]:
    with db.connection() as conn:
        dead_letter_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT p.article_id, p.processing_status, p.attempts, p.last_error, p.updated_at,
                       n.title, n.publisher, n.language
                FROM live_article_processing p
                LEFT JOIN live_news_items n ON n.id = p.article_id
                WHERE p.processing_status = 'failed' AND p.attempts >= 3
                ORDER BY p.updated_at DESC LIMIT 50
                """
            ).fetchall()
        ]
        retryable_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT p.article_id, p.processing_status, p.attempts, p.last_error, p.updated_at,
                       n.title, n.publisher
                FROM live_article_processing p
                LEFT JOIN live_news_items n ON n.id = p.article_id
                WHERE p.processing_status IN ('pending', 'processing')
                   OR (p.processing_status = 'failed' AND p.attempts < 3)
                ORDER BY p.updated_at ASC LIMIT 50
                """
            ).fetchall()
        ]

    # Honest readiness check for external benchmark & optional model weights
    bench_csv = settings.DATA_DIR / "benchmarks" / "bilingual_500_annotation_template.csv"
    human_annotated_cnt = 0
    if bench_csv.exists():
        import csv
        with bench_csv.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                a1 = (row.get("annotator_1_id") or "").strip()
                a2 = (row.get("annotator_2_id") or "").strip()
                g = (row.get("gold_verdict") or "").strip()
                if a1 and not a1.startswith("<") and a2 and not a2.startswith("<") and a1 != a2 and g:
                    human_annotated_cnt += 1

    deepfake_caps = deepfake_service.get_capabilities()
    audio_caps = audio_analysis_service.get_capabilities()
    scanner_status = malware_scanner_service.get_scanner_status()

    return {
        "dead_letter_queue": {
            "count": len(dead_letter_rows),
            "items": dead_letter_rows,
        },
        "pending_or_retryable_queue": {
            "count": len(retryable_rows),
            "items": retryable_rows,
        },
        "worker_queue": get_worker_queue_status(),
        "gap_closure_readiness": {
            "bilingual_500_benchmark": {
                "status": "COMPLETE_AND_VALIDATED" if human_annotated_cnt >= 500 else "PENDING_EXTERNAL_VALIDATION",
                "human_annotated_count": human_annotated_cnt,
                "target_count": 500,
                "remaining_gap": max(0, 500 - human_annotated_cnt),
                "workflow_cli": "scripts/bilingual_annotation_cli.py",
            },
            "kannada_asr": {
                "indic_whisper_installed": bool(audio_caps.get("indic_whisper_configured")),
                "fallback_engine": "openai-whisper-base (with strict non-substitution Kannada script guard)",
                "status": "READY" if audio_caps.get("indic_whisper_configured") else "MISSING_INDICWHISPER_WEIGHTS",
            },
            "neural_deepfake_classifier": {
                "onnx_checkpoint_present": bool(deepfake_caps.get("neural_face_manipulation_classifier", {}).get("available")),
                "active_mode": "Signal-Level Forensic Screening Only (YuNet + ELA + Noise + EXIF + Temporal)",
                "integration_path": deepfake_caps.get("neural_face_manipulation_classifier", {}).get("integration_path"),
            },
            "clamav_malware_scanner": {
                "available": scanner_status["available"],
                "active_engine": scanner_status["active_engine"],
                "policy": scanner_status["quarantine_policy"],
            },
        },
    }


@router.post("/retry-dead-letter", summary="Reset dead-letter failed articles and trigger safe recovery cycle")
def retry_dead_letter_articles(
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    with db.connection() as conn:
        cur = conn.execute(
            """
            UPDATE live_article_processing
            SET processing_status = 'pending', attempts = 0, last_error = NULL
            WHERE processing_status = 'failed'
            """
        )
        reset_count = int(cur.rowcount or 0)
    recovery = live_news_service.recover_unfinished_articles(max_batch=25)
    db.log_audit(
        "dead_letter_retry_triggered",
        "system_operations",
        actor_id=user["id"] if user else None,
        details={"reset_count": reset_count, "recovery": recovery},
    )
    return {"reset_failed_articles": reset_count, "recovery_result": recovery}


@router.get("/corpus", summary="Browse verified local ground-truth evidence passages")
def list_verified_corpus() -> Dict[str, Any]:
    items = [
        {k: v for k, v in rec.items() if not k.startswith("_")}
        for rec in evidence_retrieval_service.corpus
    ]
    return {
        "total": len(items),
        "stats": evidence_retrieval_service.get_corpus_stats(),
        "passages": items,
    }


@router.get("/methodology", summary="Transparent TruthLens 2.0 verification methodology & verdict taxonomy")
def get_methodology() -> Dict[str, Any]:
    return {
        "promise": "Understand what is being claimed, see the evidence supporting or contradicting it, understand why the conclusion was reached, and know when there is insufficient evidence.",
        "verdict_taxonomy": [
            {"code": "SUPPORTED", "label_kn": VERDICT_LABELS_KN["SUPPORTED"], "description": "Directly corroborated by relevant, aligned evidence from verified records."},
            {"code": "CONTRADICTED", "label_kn": VERDICT_LABELS_KN["CONTRADICTED"], "description": "Directly refuted by primary documents, official records, or independent fact-checks."},
            {"code": "MISLEADING_CONTEXT", "label_kn": VERDICT_LABELS_KN["MISLEADING_CONTEXT"], "description": "Contains a factual kernel but omits mandatory context, conditions, or exaggerates scope."},
            {"code": "PARTIALLY_SUPPORTED", "label_kn": VERDICT_LABELS_KN["PARTIALLY_SUPPORTED"], "description": "Parts of the claim are supported while other parts are contradicted or uncorroborated."},
            {"code": "OUTDATED_INFORMATION", "label_kn": VERDICT_LABELS_KN["OUTDATED_INFORMATION"], "description": "Recycles older events, statistics, or media outside their original timeframe."},
            {"code": "OPINION_OR_NON_FACTUAL", "label_kn": VERDICT_LABELS_KN["OPINION_OR_NON_FACTUAL"], "description": "Subjective opinion, value judgment, future prediction, or rhetorical question."},
            {"code": "SATIRE_OR_PARODY", "label_kn": VERDICT_LABELS_KN["SATIRE_OR_PARODY"], "description": "Content marked or originating as satire/parody rather than factual journalism."},
            {"code": "UNVERIFIABLE", "label_kn": VERDICT_LABELS_KN["UNVERIFIABLE"], "description": "Cannot be conclusively proven or disproven with available documentary evidence."},
            {"code": "INSUFFICIENT_EVIDENCE", "label_kn": VERDICT_LABELS_KN["INSUFFICIENT_EVIDENCE"], "description": "TruthLens abstained because no sufficiently relevant evidence was found."},
        ],
        "source_categories": SOURCE_CATEGORY_SPECS,
        "integrity_guarantees": [
            "No binary FAKE/REAL forcing when evidence is mixed or absent.",
            "No fabricated citations, publication dates, or fixed AI confidence numbers.",
            "Duplicated or syndicated reporting from the same primary source is tracked via lineage clustering and never double-counted.",
            "Government sources and independent fact-checkers are both labeled with explicit transparency caveats.",
            "Deepfake / synthetic-media detection is NOT claimed without a separately validated forensic model.",
        ],
    }
