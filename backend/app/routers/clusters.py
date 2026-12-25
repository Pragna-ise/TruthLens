"""
Clusters Router: Serves Node2Vec framing clusters, similarity matrices, and baseline distances.
"""

from fastapi import APIRouter
from ..services.data_service import data_service
from ..models.schemas import ClusterResponse

router = APIRouter(prefix="/clusters", tags=["Clusters"])

@router.get("", response_model=ClusterResponse)
def get_clusters():
    cluster_data = data_service.get_story_clusters()
    return ClusterResponse(
        n_clusters=cluster_data.get("n_clusters", 3),
        cluster_profiles=cluster_data.get("cluster_profiles", {}),
        framing_distances_to_baseline=cluster_data.get("framing_distances_to_baseline", {}),
        pairwise_channel_framing_similarity=cluster_data.get("pairwise_channel_framing_similarity", {})
    )
