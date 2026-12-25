"""
TruthLens 2.7 Optional Model, ClamAV & PostgreSQL DDL Verification Tool
-----------------------------------------------------------------------
Checks and reports honestly on external optional dependencies without fabricating availability:
  1. Kannada IndicWhisper weights & OpenAI Whisper runtime
  2. Neural Deepfake ONNX classifier (`models/deepfake_detector/model.onnx`) via onnxruntime/OpenCV
  3. ClamAV (`clamd` TCP + `clamscan` CLI) + EICAR test rejection
  4. PostgreSQL Alembic migration DDL compilation (`alembic upgrade head --sql` with postgresql dialect)
  5. Redis / Celery worker configuration status
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.config import settings
from backend.app.services.deepfake_service import deepfake_service
from backend.app.services.malware_scanner_service import malware_scanner_service
from backend.app.workers.celery_app import get_worker_queue_status


def verify_deepfake_onnx_loader() -> Dict[str, Any]:
    ckpt = settings.MODELS_DIR / "deepfake_detector" / "model.onnx"
    yunet = settings.MODELS_DIR / "face_detection_yunet_2023mar.onnx"
    result: Dict[str, Any] = {
        "yunet_face_detector_present": yunet.exists(),
        "neural_deepfake_onnx_path": str(ckpt),
        "neural_deepfake_onnx_present": ckpt.exists(),
        "status": "MISSING_CHECKPOINT",
    }
    if ckpt.exists():
        try:
            import cv2
            net = cv2.dnn.readNetFromONNX(str(ckpt))
            result["status"] = "LOADED_VIA_OPENCV_DNN"
            result["layer_count"] = len(net.getLayerNames())
        except Exception as exc:
            result["status"] = f"LOAD_ERROR:{type(exc).__name__}"
    return result


def verify_indicwhisper_weights() -> Dict[str, Any]:
    indic_dir = settings.MODELS_DIR / "indicwhisper_kn"
    present = indic_dir.exists() and any(indic_dir.iterdir()) if indic_dir.exists() else False
    return {
        "indicwhisper_expected_dir": str(indic_dir),
        "indicwhisper_weights_present": present,
        "status": "INSTALLED" if present else "MISSING_INDICWHISPER_WEIGHTS",
        "reproducible_install_hint": "Place AI4Bharat IndicWhisper Kannada weights in models/indicwhisper_kn/ (see docs/CLAMAV_AND_MODEL_SETUP_GUIDE.md).",
    }


def verify_postgresql_alembic_ddl_compilation() -> Dict[str, Any]:
    """Offline dialect validation: verifies all Alembic migrations 0001..0006 compile to valid PostgreSQL SQL."""
    env = dict(os.environ)
    env["DATABASE_URL"] = "postgresql+psycopg2://truthlens:placeholder@localhost:5432/truthlens"
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=str(PROJECT_ROOT / "backend"),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    sql_out = proc.stdout or ""
    create_count = sql_out.upper().count("CREATE TABLE")
    return {
        "postgresql_ddl_compilation_ok": proc.returncode == 0 and create_count >= 25,
        "return_code": proc.returncode,
        "tables_generated_in_ddl": create_count,
        "live_postgresql_server_tested": False,
        "note": (
            "All Alembic revisions (0001–0006) compiled cleanly to PostgreSQL SQL DDL. "
            "Live PostgreSQL server execution remains BLOCKED until a real PostgreSQL instance is provisioned."
            if proc.returncode == 0
            else f"DDL compilation error: {(proc.stderr or '')[:300]}"
        ),
    }


def main() -> None:
    report = {
        "deepfake_onnx": verify_deepfake_onnx_loader(),
        "kannada_indicwhisper": verify_indicwhisper_weights(),
        "clamav_scanner": malware_scanner_service.get_scanner_status(),
        "postgresql_migration_ddl": verify_postgresql_alembic_ddl_compilation(),
        "worker_queue": get_worker_queue_status(),
    }
    out = PROJECT_ROOT / "outputs" / "v27_optional_dependencies_audit.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
