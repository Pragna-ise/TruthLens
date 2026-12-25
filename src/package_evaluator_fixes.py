"""
Packaging script for NarrativeFlux Evaluator Fixes and Combined Full Archive
"""

import os
import zipfile
from pathlib import Path

BASE_DIR = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux")
SCRATCH_DIR = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch")

# 1. Package narrativeflux_evaluator_fixes.zip
fixes_zip = SCRATCH_DIR / "narrativeflux_evaluator_fixes.zip"
if fixes_zip.exists():
    fixes_zip.unlink()

with zipfile.ZipFile(fixes_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
    # data/transcripts/kn/
    kn_dir = BASE_DIR / "data" / "transcripts" / "kn"
    for root, _, files in os.walk(kn_dir):
        for f in files:
            p = Path(root) / f
            zipf.write(p, str(p.relative_to(BASE_DIR)).replace("\\", "/"))
            
    # docs/ (including asr_decision.md, asr_comparison_examples.md)
    docs_dir = BASE_DIR / "docs"
    for root, _, files in os.walk(docs_dir):
        for f in files:
            p = Path(root) / f
            zipf.write(p, str(p.relative_to(BASE_DIR)).replace("\\", "/"))

    # data/factcheck_ground_truth/
    gt_dir = BASE_DIR / "data" / "factcheck_ground_truth"
    for root, _, files in os.walk(gt_dir):
        for f in files:
            p = Path(root) / f
            zipf.write(p, str(p.relative_to(BASE_DIR)).replace("\\", "/"))

    # data/processed/verification_coverage.json
    cov_file = BASE_DIR / "data" / "processed" / "verification_coverage.json"
    if cov_file.exists():
        zipf.write(cov_file, "data/processed/verification_coverage.json")

    # src/inference/
    inf_dir = BASE_DIR / "src" / "inference"
    for root, _, files in os.walk(inf_dir):
        for f in files:
            p = Path(root) / f
            zipf.write(p, str(p.relative_to(BASE_DIR)).replace("\\", "/"))

    # frontend/
    fe_dir = BASE_DIR / "frontend"
    for root, _, files in os.walk(fe_dir):
        # Exclude node_modules to keep zip lightweight and fast
        if "node_modules" in root:
            continue
        for f in files:
            p = Path(root) / f
            zipf.write(p, str(p.relative_to(BASE_DIR)).replace("\\", "/"))

print(f"Created narrativeflux_evaluator_fixes.zip: {fixes_zip.stat().st_size / 1024:.1f} KB")

# 2. Package updated narrativeflux_full_phase0_to_7.zip
full_zip = SCRATCH_DIR / "narrativeflux_full_phase0_to_7.zip"
if full_zip.exists():
    full_zip.unlink()

with zipfile.ZipFile(full_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(BASE_DIR):
        if "node_modules" in root or ".git" in root:
            continue
        for f in files:
            p = Path(root) / f
            zipf.write(p, str(p.relative_to(BASE_DIR.parent)).replace("\\", "/"))

print(f"Created updated narrativeflux_full_phase0_to_7.zip: {full_zip.stat().st_size / (1024*1024):.2f} MB")
