"""
Package complete NarrativeFlux final project into narrativeflux_final_project.zip
"""

import os
import zipfile
from pathlib import Path

BASE_DIR = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux")
SCRATCH_DIR = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch")

final_zip = SCRATCH_DIR / "narrativeflux_final_project.zip"
if final_zip.exists():
    final_zip.unlink()

print("Packaging complete NarrativeFlux repository...")
with zipfile.ZipFile(final_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(BASE_DIR):
        # Exclude node_modules, __pycache__, and .git to keep zip clean and fast
        if "node_modules" in root or "__pycache__" in root or ".git" in root:
            continue
        for f in files:
            p = Path(root) / f
            zipf.write(p, str(p.relative_to(BASE_DIR.parent)).replace("\\", "/"))

size_mb = final_zip.stat().st_size / (1024 * 1024)
size_gb = size_mb / 1024
print(f"Successfully created: {final_zip.name} ({size_mb:.2f} MB / {size_gb:.2f} GB)")
