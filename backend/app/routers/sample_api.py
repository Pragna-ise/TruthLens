"""
Isolated Demo / Archival Sample Data Endpoints (Mounted strictly under /api/v1/demo)
Never shadows production verification or observatory routes, and never silently falls
back to record [0] when a requested ID does not exist.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/v1/demo", tags=["Demo Archive (Explicitly Labelled)"])

SAMPLE_DIR = Path(__file__).resolve().parent.parent.parent / "sample_data"


def _load_json(filename: str):
    p = SAMPLE_DIR / filename
    if not p.exists():
        raise HTTPException(status_code=404, detail=f"Demo archive file '{filename}' not found.")
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/channels")
def get_demo_channels() -> List[Dict[str, Any]]:
    return _load_json("channels.json")


@router.get("/stories")
def get_demo_stories() -> List[Dict[str, Any]]:
    return _load_json("stories.json")


@router.get("/stories/{story_id}")
def get_demo_story_detail(story_id: str) -> Dict[str, Any]:
    stories = _load_json("stories.json")
    for s in stories:
        if s.get("id") == story_id:
            return s
    raise HTTPException(status_code=404, detail=f"Demo story '{story_id}' not found.")


@router.get("/contagion/{story_id}")
def get_demo_contagion_by_story(story_id: str) -> Dict[str, Any]:
    contagion_list = _load_json("contagion.json")
    for item in contagion_list:
        if item.get("story_id") == story_id:
            return item
    raise HTTPException(status_code=404, detail=f"No contagion cascade found for story '{story_id}'.")


@router.get("/fact-checks/{story_id}")
def get_demo_fact_checks_for_story(story_id: str) -> Dict[str, Any]:
    data = _load_json("fact_checks.json")
    if story_id in data:
        return data[story_id]
    raise HTTPException(status_code=404, detail=f"No demo fact-check entries found for story '{story_id}'.")
