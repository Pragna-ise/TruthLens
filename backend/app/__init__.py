"""
TruthSense FastAPI Backend Application Package
"""
import sys
from pathlib import Path

# Ensure root paths are in sys.path
_current_dir = Path(__file__).resolve().parent
_backend_dir = _current_dir.parent
_project_root = _backend_dir.parent

for p in [str(_project_root), str(_backend_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from .main import app

__all__ = ["app"]
