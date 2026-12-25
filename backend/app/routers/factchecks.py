"""
Fact-Checks Router: Serves fact-check advisories, clip ground truth alignments, and verification verdicts.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from ..services.data_service import data_service
from ..models.schemas import FactCheckItem, ClipFactCheckResponse

router = APIRouter(prefix="/fact-checks", tags=["Fact Checks"])

@router.get("", response_model=List[FactCheckItem])
def list_fact_checks(
    source: Optional[str] = Query(None, description="Filter by source (e.g. 'PIB Fact Check' or 'Alt News')")
):
    all_fc = data_service.get_all_factchecks()
    result = []
    for item in all_fc:
        org = item.get("organization", "Fact-Check Authority")
        if source and source.lower() not in org.lower():
            continue
        result.append(FactCheckItem(
            id=item.get("id", "fc_00"),
            claim=item.get("claim", ""),
            verdict=item.get("verdict", "False / Misleading"),
            organization=org,
            source_url=item.get("source_url", "https://pib.gov.in/factcheck"),
            date=item.get("date"),
            related_event=item.get("related_event"),
            details=item.get("details")
        ))
    return result

@router.get("/{clip_id}", response_model=ClipFactCheckResponse)
def get_clip_fact_check(clip_id: str):
    data = data_service.get_clip_factchecks(clip_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Clip '{clip_id}' not found in manifest.")
    return ClipFactCheckResponse(**data)
