"""
Package complete NarrativeFlux final demo and end-to-end working zip files
"""

import os
import zipfile
from pathlib import Path

BASE_DIR = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux")
SCRATCH_DIR = Path(r"C:\Users\Pragna\.gemini\antigravity\scratch")

demo_zip = SCRATCH_DIR / "narrativeflux_final_demo.zip"
if demo_zip.exists():
    demo_zip.unlink()

print("Packaging NarrativeFlux Final Demo...")
with zipfile.ZipFile(demo_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(BASE_DIR):
        # Exclude node_modules, __pycache__, and .git
        if "node_modules" in root or "__pycache__" in root or ".git" in root:
            continue
        for f in files:
            p = Path(root) / f
            zipf.write(p, str(p.relative_to(BASE_DIR.parent)).replace("\\", "/"))

demo_size_mb = demo_zip.stat().st_size / (1024 * 1024)
demo_size_gb = demo_size_mb / 1024
print(f"Successfully created: {demo_zip.name} ({demo_size_mb:.2f} MB / {demo_size_gb:.2f} GB)")

# Also ensure narrativeflux_final_project.zip is synced
proj_zip = SCRATCH_DIR / "narrativeflux_final_project.zip"
if not proj_zip.exists() or proj_zip.stat().st_size < 1000:
    import shutil
    shutil.copy2(demo_zip, proj_zip)
    print(f"Synced {proj_zip.name}")
