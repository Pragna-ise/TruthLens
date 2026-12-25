"""
Bias Index Router: Serves composite bias scores, rankings, per-story breakdowns, and rolling series.
"""

from fastapi import APIRouter
from ..services.data_service import data_service
from ..models.schemas import BiasIndexResponse

router = APIRouter(prefix="/bias-index", tags=["Bias Index"])

@router.get("", response_model=BiasIndexResponse)
def get_bias_index():
    bias_data = data_service.get_bias_index()
    return BiasIndexResponse(
        formula=bias_data.get("formula", "0.7 * (contradicted / total) + 0.3 * (framing_distance)"),
        explanation=bias_data.get("explanation", "Calculates composite media bias combining empirical factual veracity with narrative framing divergence."),
        overall_channel_rankings=bias_data.get("overall_channel_rankings", []),
        per_story_bias_index=bias_data.get("per_story_bias_index", {}),
        rolling_bias_index=bias_data.get("rolling_bias_index", {})
    )
