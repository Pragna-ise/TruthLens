"""
FastAPI Server Entrypoint for TruthSense & TruthLens
"""
import sys
from pathlib import Path

# Ensure backend and project root are in sys.path
_current_dir = Path(__file__).resolve().parent
_project_root = _current_dir.parent

for p in [str(_project_root), str(_current_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from app.main import app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
