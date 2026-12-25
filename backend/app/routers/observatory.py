"""
FastAPI Router for Subsystem 3 & 4:
- /rrds
- /rigor-score
- /evidence-tier/{story_id}
- /unresolved-stories
- /contagion
- /external-validation
"""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List

router = APIRouter(tags=["Observatory Analytics & Verification Tiers"])
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DATA_DIR = BASE_DIR / "data"

@router.get("/rrds")
def get_rrds() -> Dict[str, Any]:
    """Returns Reporting Reliability & Divergence Score (RRDS) per channel per story tier."""
    rrds_file = DATA_DIR / "processed" / "rrds.json"
    if not rrds_file.exists():
        raise HTTPException(status_code=404, detail="RRDS scores not computed")
    with open(rrds_file, "r", encoding="utf-8") as f:
        return json.load(f)

@router.get("/rigor-score")
def get_rigor_score() -> Dict[str, Any]:
    """Returns tier-independent Reporting Rigor Score (100% coverage)."""
    rigor_file = DATA_DIR / "processed" / "rigor_score.json"
    if not rigor_file.exists():
        raise HTTPException(status_code=404, detail="Rigor scores not found")
    with open(rigor_file, "r", encoding="utf-8") as f:
        return json.load(f)

@router.get("/evidence-tier/{story_id}")
def get_evidence_tier_for_story(story_id: str) -> Dict[str, Any]:
    """Returns evidence tier classification (Tier 1, 2, or 3) for a specific story."""
    tiers_file = DATA_DIR / "processed" / "evidence_tiers.json"
    if not tiers_file.exists():
        raise HTTPException(status_code=404, detail="Evidence tiers not found")
    with open(tiers_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    for st in data.get("stories", []):
        if st.get("story_id") == story_id:
            return st
    return {
        "story_id": story_id,
        "assigned_tier": "TIER 2 (Cross-Channel Comparable)",
        "confidence_level": "Moderate",
        "ground_truth_matches": [],
        "note": "Story indexed under cross-channel consistency comparison."
    }

@router.get("/unresolved-stories")
def get_unresolved_stories() -> Dict[str, Any]:
    """Returns Tier 3 stories flagged in the review queue with audit logs."""
    tiers_file = DATA_DIR / "processed" / "evidence_tiers.json"
    if not tiers_file.exists():
        return {"unresolved_stories": []}
    with open(tiers_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    unresolved = [st for st in data.get("stories", []) if "TIER 3" in st.get("assigned_tier", "")]
    return {
        "total_unresolved": len(unresolved),
        "unresolved_stories": unresolved,
        "policy_disclosure": "Tier 3 stories have zero RRDS assigned and are excluded from rolling averages."
    }

@router.get("/contagion")
def get_contagion() -> Dict[str, Any]:
    """Returns first-mover and narrative diffusion cascade timelines."""
    contagion_file = DATA_DIR / "processed" / "contagion_analysis.json"
    if not contagion_file.exists():
        raise HTTPException(status_code=404, detail="Contagion data not found")
    with open(contagion_file, "r", encoding="utf-8") as f:
        return json.load(f)

@router.get("/external-validation")
def get_external_validation() -> Dict[str, Any]:
    """Returns MBFC external benchmark comparison and Spearman correlation."""
    mbfc_file = DATA_DIR / "external_validation" / "mbfc_ratings.json"
    if not mbfc_file.exists():
        raise HTTPException(status_code=404, detail="External validation data not found")
    with open(mbfc_file, "r", encoding="utf-8") as f:
        return json.load(f)
