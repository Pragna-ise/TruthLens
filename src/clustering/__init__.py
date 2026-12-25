"""
NarrativeFlux Clustering & Graph Embeddings Package (Phase 5)
Provides:
- Node2Vec representation learning on the multi-relational Knowledge Graph
- Channel framing pattern clustering (KMeans / Hierarchical)
- Story-level framing divergence analysis
"""

from .node2vec_trainer import train_node2vec_embeddings
from .channel_clusterer import cluster_channels

__all__ = [
    "train_node2vec_embeddings",
    "cluster_channels"
]
