"""
Inference Router: Executes genuine local ML models on demand.
Never fabricates predictions; returns HTTP 503 with structured status if a model is unavailable.
"""

from fastapi import APIRouter, HTTPException
from ..services.inference_service import inference_service
from ..models.schemas import (
    FramingInferenceRequest,
    FramingInferenceResponse,
    ClaimVerificationRequest,
    ClaimVerificationResponse,
    SimilarityRequest,
    SimilarityResponse,
)

router = APIRouter(prefix="/inference", tags=["Model Inference"])


@router.get("/health", summary="Report per-model load status")
def inference_model_health():
    return inference_service.get_health_report()


@router.post("/framing", response_model=FramingInferenceResponse)
def infer_framing(req: FramingInferenceRequest):
    """Classifies framing event, blame target, and sympathy target across English & Kannada."""
    res = inference_service.predict_framing(req.text)
    if not res.get("available"):
        raise HTTPException(
            status_code=503,
            detail={
                "status": "model_unavailable",
                "model": "framing_classifier",
                "reason": res.get("reason", "Framing classifier unavailable."),
            },
        )
    return FramingInferenceResponse(
        input_text=req.text,
        predicted_framing_event=res["predicted_framing_event"],
        event_confidence=float(res["event_confidence"]),
        predicted_blame_target=res["predicted_blame_target"],
        blame_confidence=float(res["blame_confidence"]),
        predicted_sympathy_target=res["predicted_sympathy_target"],
        sympathy_confidence=float(res["sympathy_confidence"]),
    )


@router.post("/verify-claim", response_model=ClaimVerificationResponse)
def infer_verify_claim(req: ClaimVerificationRequest):
    """Runs the local NLI interaction head against supplied evidence text."""
    res = inference_service.verify_claim(req.claim, req.evidence)
    if not res.get("available"):
        raise HTTPException(
            status_code=503,
            detail={
                "status": "model_unavailable",
                "model": "claim_verifier",
                "reason": res.get("reason", "Claim verifier model unavailable."),
            },
        )
    return ClaimVerificationResponse(
        claim=req.claim,
        evidence_context=req.evidence,
        verdict=res["verdict"],
        confidence=float(res["confidence"]),
        class_probabilities=res["class_probabilities"],
    )


@router.post("/similarity", response_model=SimilarityResponse)
def infer_similarity(req: SimilarityRequest):
    """Computes genuine cross-lingual cosine similarity between two texts."""
    res = inference_service.compute_similarity(req.text_1, req.text_2)
    if not res.get("available"):
        raise HTTPException(
            status_code=503,
            detail={
                "status": "model_unavailable",
                "model": "sentence_embedder",
                "reason": res.get("reason", "Sentence embedder model unavailable."),
            },
        )
    return SimilarityResponse(
        text_1=req.text_1,
        text_2=req.text_2,
        cosine_similarity=float(res["cosine_similarity"]),
        is_same_story=bool(res["is_same_story"]),
        match_confidence=float(res["match_confidence"]),
    )
