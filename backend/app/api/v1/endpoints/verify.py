"""
TruthLens 2.0 Core Verification, Cross-Lingual Comparison, Reports & Reviews Endpoints
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from ....services.cross_lingual_service import cross_lingual_service
from ....services.history_service import history_service
from ....services.report_service import report_service
from ....services.verification_service import verification_service
from .auth import get_optional_current_user

router = APIRouter()

ALLOWED_VERDICTS = {
    "SUPPORTED",
    "CONTRADICTED",
    "MISLEADING_CONTEXT",
    "PARTIALLY_SUPPORTED",
    "OUTDATED_INFORMATION",
    "OPINION_OR_NON_FACTUAL",
    "SATIRE_OR_PARODY",
    "UNVERIFIABLE",
    "INSUFFICIENT_EVIDENCE",
}


class VerifyClaimRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=6000, description="Claim, headline, social post, or article excerpt")
    language: str = Field("auto", description="'auto', 'en', or 'kn'")
    title: Optional[str] = Field(None, max_length=200)
    save_to_history: bool = Field(True, description="Persist full investigation provenance to database")


class VerifyUrlRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2048, description="Public HTTP(S) article URL to fetch and verify")
    language: str = Field("auto", description="'auto', 'en', or 'kn'")
    save_to_history: bool = Field(True)


class CompareNewsRequest(BaseModel):
    text_a: str = Field(..., min_length=3, max_length=4000, description="First claim or report (e.g., English)")
    text_b: str = Field(..., min_length=3, max_length=4000, description="Second claim or report (e.g., Kannada)")
    label_a: str = Field("English Report", max_length=80)
    label_b: str = Field("Kannada Report", max_length=80)


class HumanReviewRequest(BaseModel):
    reviewer_name: str = Field(..., min_length=2, max_length=120)
    assessed_verdict: str = Field(..., description="One of the 9 TruthLens verdict labels")
    notes: str = Field(..., min_length=5, max_length=2000)


@router.post("/verify/claim", summary="Verify a text claim, headline, or social media post")
def verify_claim_endpoint(
    req: VerifyClaimRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    lang = req.language.lower().strip()
    if lang not in ("auto", "en", "kn"):
        raise HTTPException(status_code=400, detail="Language must be 'auto', 'en', or 'kn'.")

    result = verification_service.verify_text(
        input_text=req.text,
        language_hint=lang,
        input_type="text",
        title=req.title,
    )
    if req.save_to_history:
        result = history_service.save_investigation(result, user_id=user["id"] if user else None)
    return result


@router.post("/verify/url", summary="Fetch a public article URL (SSRF-safe) and verify extracted claims")
def verify_url_endpoint(
    req: VerifyUrlRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    lang = req.language.lower().strip()
    if lang not in ("auto", "en", "kn"):
        raise HTTPException(status_code=400, detail="Language must be 'auto', 'en', or 'kn'.")

    result = verification_service.verify_url(req.url, language_hint=lang)
    if not result.get("available"):
        raise HTTPException(
            status_code=422,
            detail={
                "status": "url_unavailable",
                "url": result.get("url", req.url),
                "reason": result.get("reason", "Unable to retrieve external article."),
            },
        )
    if req.save_to_history:
        result = history_service.save_investigation(result, user_id=user["id"] if user else None)
    return result


@router.post("/compare", summary="Cross-Lingual English & Kannada Claim Consistency Comparison")
def compare_claims_endpoint(req: CompareNewsRequest) -> Dict[str, Any]:
    return cross_lingual_service.compare(
        text_a=req.text_a,
        text_b=req.text_b,
        label_a=req.label_a,
        label_b=req.label_b,
    )


@router.get("/investigations/{investigation_id}", summary="Retrieve full saved investigation by ID (owner-enforced for private records)")
def get_investigation_detail(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    try:
        inv = history_service.get_investigation(
            investigation_id,
            viewer_id=user["id"] if user else None,
            viewer_role=user.get("role", "user") if user else "anonymous",
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="You do not have permission to access this private investigation.")
    if not inv:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    return inv


@router.get("/investigations/{investigation_id}/stability", summary="Verdict Stability Explorer (evidence dependency & revision sensitivity)")
def get_investigation_stability(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    try:
        inv = history_service.get_investigation(
            investigation_id,
            viewer_id=user["id"] if user else None,
            viewer_role=user.get("role", "user") if user else "anonymous",
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="You do not have permission to access this private investigation.")
    if not inv:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    return verification_service.build_verdict_stability(inv)


@router.post("/investigations/{investigation_id}/reviews", status_code=201, summary="Record a human reviewer note")
def add_human_review_endpoint(
    investigation_id: str,
    req: HumanReviewRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    verdict_norm = req.assessed_verdict.strip().upper()
    if verdict_norm not in ALLOWED_VERDICTS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid verdict '{req.assessed_verdict}'. Allowed values: {sorted(ALLOWED_VERDICTS)}",
        )
    review = history_service.add_human_review(
        investigation_id=investigation_id,
        reviewer_name=req.reviewer_name.strip(),
        assessed_verdict=verdict_norm,
        notes=req.notes.strip(),
        reviewer_id=user["id"] if user else None,
    )
    if not review:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")
    return review


@router.get("/reports/{share_token}", summary="Retrieve a shareable investigation report (JSON or Markdown)")
def get_shareable_report(
    share_token: str,
    format: str = Query("json", pattern="^(json|markdown)$"),
):
    report = report_service.get_report_by_token(share_token)
    if not report:
        raise HTTPException(status_code=404, detail="Shared report not found.")
    if format == "markdown":
        return PlainTextResponse(report_service.render_markdown(report), media_type="text/markdown")
    return report
