"""
FastAPI Server Launcher for NarrativeFlux
"""

import sys
import uvicorn
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(BACKEND_DIR))

if __name__ == "__main__":
    print("=" * 70)
    print("Starting NarrativeFlux FastAPI Backend Server...")
    print("Docs: http://127.0.0.1:8000/docs")
    print("Redoc: http://127.0.0.1:8000/redoc")
    print("=" * 70)
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=False)
