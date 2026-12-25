"""
TruthLens 2.5 Community Signal Endpoints (Parts 6, 7 & 10)
----------------------------------------------------------
Enforces four strictly separated access views:
  1. PUBLIC SUBMISSION FORM          (POST /api/v1/community/reports — anonymous, no account required)
  2. SUBMITTER RECEIPT STATUS        (GET  /api/v1/community/reports/status/{id} & DELETE with receipt token)
  3. REDACTED PUBLIC SUMMARY         (GET  /api/v1/community/public — reviewer-approved summaries only)
  4. AUTHORIZED REVIEWER CONSOLE     (/api/v1/community/reviewer/* — strictly requires JWT auth)
"""

from __future__ import annotations

from collections import defaultdict, deque
import time
from typing import Any, Dict, List, Optional, Tuple
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field

from ....core.config import settings
from ....services.community_signal_service import (
    ALLOWED_CATEGORIES,
    ANONYMITY_LIMITATIONS_NOTICE,
    COMMUNITY_STATUSES,
    community_signal_service,
)
from ....services.malware_scanner_service import malware_scanner_service
from .auth import require_current_user

router = APIRouter(prefix="/community")

# Dedicated anonymous submission rate limiter (never logs IP to DB; in-memory sliding 60s window only)
_submit_buckets: Dict[str, deque] = defaultdict(deque)


def _check_submit_rate_limit(client_key: str) -> None:
    now = time.monotonic()
    q = _submit_buckets[client_key]
    while q and now - q[0] > 60.0:
        q.popleft()
    if len(q) >= settings.COMMUNITY_SUBMIT_RATE_LIMIT_PER_MIN:
        raise HTTPException(
            status_code=429,
            detail="Anonymous submission rate limit exceeded. Please wait a minute before submitting again.",
        )
    q.append(now)


class ReviewReportRequest(BaseModel):
    new_status: str = Field(..., description="Target community report status")
    notes: str = Field(..., min_length=4, max_length=2000)
    approve_public_summary: Optional[bool] = None
    abuse_flag: Optional[str] = Field(None, max_length=64)


class ReviewMatchRequest(BaseModel):
    review_status: str = Field(..., pattern="^(confirmed_match|partial_match|rejected_false_match|needs_more_info)$")
    review_notes: str = Field(..., min_length=3, max_length=2000)


@router.get("/info", summary="Community Signal categories, status taxonomy, ClamAV status & honest anonymity limitations")
def community_info() -> Dict[str, Any]:
    return {
        "categories": list(ALLOWED_CATEGORIES),
        "statuses": list(COMMUNITY_STATUSES),
        "anonymity_limitations_notice": ANONYMITY_LIMITATIONS_NOTICE,
        "accepted_attachments": ["JPG", "JPEG", "PNG", "WEBP", "PDF", "MP4", "WEBM"],
        "max_upload_mb": 15,
        "exif_gps_stripping_enabled": True,
        "malware_scanner": malware_scanner_service.get_scanner_status(),
    }


@router.post("/reports", status_code=201, summary="Submit an anonymous community event report (English or Kannada)")
async def submit_community_report(
    request: Request,
    title: str = Form(..., min_length=4, max_length=240),
    description: str = Form(..., min_length=10, max_length=6000),
    category: str = Form("Regional Event"),
    approximate_location: str = Form(..., min_length=2, max_length=200),
    event_occurred_at: Optional[str] = Form(None),
    language: str = Form("auto"),
    protected_exact_location: Optional[str] = Form(None),
    location_consent: bool = Form(False),
    optional_contact: Optional[str] = Form(None),
    additional_observations: Optional[str] = Form(None),
    attachment: Optional[UploadFile] = File(None),
) -> Dict[str, Any]:
    client_key = request.client.host if request.client else "anonymous"
    _check_submit_rate_limit(client_key)
    attachments: List[Tuple[str, bytes]] = []
    if attachment is not None and attachment.filename:
        raw_bytes = await attachment.read()
        attachments.append((attachment.filename, raw_bytes))
    try:
        return community_signal_service.submit_report(
            title=title,
            description=description,
            category=category,
            approximate_location=approximate_location,
            event_occurred_at=event_occurred_at,
            language=language,
            protected_exact_location=protected_exact_location,
            location_consent=location_consent,
            optional_contact=optional_contact,
            additional_observations=additional_observations,
            attachments=attachments,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/reports/status/{public_report_id}", summary="Check safe public receipt status (never exposes private metadata)")
def get_community_report_status(public_report_id: str) -> Dict[str, Any]:
    res = community_signal_service.get_public_receipt_status(public_report_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"Community report '{public_report_id}' not found.")
    return res


@router.delete("/reports/{public_report_id}", summary="Delete an anonymous report using its secret receipt token")
def delete_own_community_report(
    public_report_id: str,
    receipt_token: str = Header(..., alias="X-Receipt-Token"),
) -> Dict[str, Any]:
    outcome = community_signal_service.delete_by_submitter_receipt(public_report_id, receipt_token)
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Community report not found.")
    if outcome == "forbidden":
        raise HTTPException(status_code=403, detail="Invalid receipt token.")
    return {"deleted": True, "public_report_id": public_report_id}


@router.get("/public", summary="View reviewer-approved redacted public community summaries")
def list_public_community_summaries(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
) -> Dict[str, Any]:
    return community_signal_service.list_redacted_public_summaries(page=page, page_size=page_size)


# ==============================================================================
# AUTHORIZED REVIEWER CONSOLE (JWT REQUIRED — 401 IF UNAUTHENTICATED)
# ==============================================================================
@router.get("/reviewer/reports", summary="Authorized Reviewer Console: list community reports & matches")
def reviewer_list_reports(
    status: str = Query(default="all"),
    unmatched_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: Dict[str, Any] = Depends(require_current_user),
) -> Dict[str, Any]:
    return community_signal_service.list_reviewer_reports(
        status=status,
        unmatched_only=unmatched_only,
        page=page,
        page_size=page_size,
    )


@router.get("/reviewer/reports/{public_report_id}", summary="Authorized Reviewer Console: inspect early-signal detail & matches")
def reviewer_get_report(
    public_report_id: str,
    user: Dict[str, Any] = Depends(require_current_user),
) -> Dict[str, Any]:
    detail = community_signal_service.get_reviewer_report_detail(public_report_id)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Community report '{public_report_id}' not found.")
    return detail


@router.post("/reviewer/reports/{public_report_id}/review", summary="Authorized Reviewer Console: update status, moderation flag & summary approval")
def reviewer_update_report(
    public_report_id: str,
    req: ReviewReportRequest,
    user: Dict[str, Any] = Depends(require_current_user),
) -> Dict[str, Any]:
    try:
        updated = community_signal_service.review_report(
            public_report_id=public_report_id,
            reviewer_id=user["id"],
            reviewer_name=user.get("full_name") or user.get("email") or "Reviewer",
            new_status=req.new_status,
            notes=req.notes,
            approve_public_summary=req.approve_public_summary,
            abuse_flag=req.abuse_flag,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not updated:
        raise HTTPException(status_code=404, detail=f"Community report '{public_report_id}' not found.")
    return updated


@router.post("/reviewer/matches/{match_id}/review", summary="Authorized Reviewer Console: review a COMMUNITY_REPORT_TO_NEWS_MATCH")
def reviewer_update_match(
    match_id: str,
    req: ReviewMatchRequest,
    user: Dict[str, Any] = Depends(require_current_user),
) -> Dict[str, Any]:
    try:
        res = community_signal_service.review_match(
            match_id=match_id,
            reviewer_id=user["id"],
            review_status=req.review_status,
            review_notes=req.review_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not res:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' not found.")
    return res


@router.delete("/reviewer/reports/{public_report_id}", summary="Authorized Reviewer Console: permanently delete a community report and its files")
def reviewer_delete_report(
    public_report_id: str,
    user: Dict[str, Any] = Depends(require_current_user),
) -> Dict[str, Any]:
    ok = community_signal_service.reviewer_delete_report(public_report_id, reviewer_id=user["id"])
    if not ok:
        raise HTTPException(status_code=404, detail=f"Community report '{public_report_id}' not found.")
    return {"deleted": True, "public_report_id": public_report_id}
