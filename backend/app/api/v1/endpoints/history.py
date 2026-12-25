"""
TruthLens 2.0 Investigation History Endpoints (Real Relational DB Persistence)
------------------------------------------------------------------------------
Replaces hardcoded `DEMO_HISTORY` with paginated, searchable, filterable database queries.
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from ....services.history_service import history_service
from .auth import get_optional_current_user

router = APIRouter()


@router.get("/", summary="List persisted investigations with pagination, search, and filters")
@router.get("", include_in_schema=False)
def list_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, max_length=200),
    verdict: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    input_type: Optional[str] = Query(default=None),
    mine_only: bool = Query(default=False),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    if mine_only and not user:
        raise HTTPException(status_code=401, detail="Authentication is required when mine_only=true.")
    uid = user["id"] if (mine_only and user) else None
    return history_service.list_investigations(
        page=page,
        page_size=page_size,
        search=search,
        verdict=verdict,
        language=language,
        input_type=input_type,
        user_id=uid,
        viewer_id=user["id"] if user else None,
        viewer_role=user.get("role", "user") if user else "anonymous",
    )


@router.delete("/{investigation_id}", summary="Delete a persisted investigation (owner-enforced)")
def delete_history_item(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    outcome = history_service.delete_investigation(
        investigation_id,
        actor_id=user["id"] if user else None,
        actor_role=user.get("role", "user") if user else "anonymous",
    )
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    if outcome == "forbidden":
        raise HTTPException(status_code=403, detail="You do not have permission to delete another user's investigation.")
    return {"deleted": True, "investigation_id": investigation_id}
