"""
Validation & Contagion Router (Repaired)
Uses configured relative DATA_DIR instead of hardcoded personal filesystem paths.
"""

import json
from fastapi import APIRouter, HTTPException
from ..core.config import settings

router = APIRouter(tags=["Validation & Research Datasets"])


@router.get("/validation/mbfc")
def get_mbfc_validation():
    p = settings.DATA_DIR / "external_validation" / "mbfc_ratings.json"
    if not p.exists():
        raise HTTPException(status_code=404, detail="MBFC validation dataset not found.")
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/validation/contagion")
def get_contagion_analysis():
    p = settings.DATA_DIR / "processed" / "contagion_analysis.json"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Contagion analysis dataset not found.")
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)
